#!/usr/bin/env python3 -I
"""harnesscheck: deterministic linter for the harness itself (context budgets, skills, MAP, tool docstrings, LESSONS, dead links, evals). Free, local, no network.
  python3 -I tools/harnesscheck.py              # <= ~25 lines; exit 1 on any ERROR (a NEW violation)
  python3 -I tools/harnesscheck.py --verbose    # every item, not the first 3 per check
  python3 -I tools/harnesscheck.py --json       # machine-readable result
  python3 -I tools/harnesscheck.py --root DIR   # lint another checkout read-only (e.g. the main checkout)
  python3 -I tools/harnesscheck.py --baseline   # write tools/harnesscheck.baseline.json = today's violations become WARN
ERROR = a violation not in the baseline; WARN = a known (baselined) one or a soft limit; INFO = measured numbers.
Budgets are the constants below (sources: research/HARNESS-UPGRADE-PLAN.md). Never raise a budget to pass: shrink the file."""
import argparse, ast, json, os, pathlib, re, sys
from pathlib import Path

# ---- budgets (one place) ----
ALWAYS_ON_TOKENS_MAX = 2500     # CLAUDE.md + always-on .claude/rules/*.md + project skill listing (name + description), chars/4
CLAUDE_MD_LINES_MAX = 200       # Claude Code memory docs: keep CLAUDE.md under ~200 lines
CLAUDE_MD_CHARS_MAX = 4000      # our own char cap (lines can be 300 chars long; lines alone hide growth)
RULE_FILE_LINES_MAX = 40        # one always-on rule file
SKILL_DESC_MAX = 1024           # Agent Skills spec max (Claude Code truncates description+when_to_use at 1,536)
SKILL_USECASE_WINDOW = 300      # "Use when/on/before..." (the trigger) must appear in the first N chars of the description
SKILL_LINES_MAX = 500           # Anthropic skill best practices: SKILL.md body under 500 lines
SKILL_TOKENS_MAX = 5000         # ... and under ~5k tokens when triggered (chars/4)
REF_TOC_LINES = 100             # a bundled reference file over N lines needs a table of contents
LESSONS_KB_WARN = 96            # LESSONS.md above this: rotate (see HARNESS-UPGRADE-PLAN.md "rotation")
LESSONS_CORE_LINES_MAX = 150    # LESSONS-CORE.md: the rules in force, about 4k tokens
LESSONS_CORE_TOKENS_MAX = 4500
CORE_STALE_MAX = 25             # lessons newer than LESSONS-CORE.md's last cite before it must be re-curated (the "rotation")
EVAL_TASKS_MIN = 15
MAX_LINES = 25                  # the whole report fits in this many lines (INFO lines go first, then detail), so it stays cheap to read
SHOW = 3                        # items printed per check unless --verbose

LESSON_RE = re.compile(r"^- (?:(\d{4}-\d{2}-\d{2}) \[(both|daily|realism)\]|\[(both|daily|realism)\] (\d{4}-\d{2}-\d{2})\b)")
CANON_RE = re.compile(r"^- \d{4}-\d{2}-\d{2} \[(both|daily|realism)\] \S")
PATH_RE = re.compile(r"(?<![\w/.~-])((?:tools|research|kit3d|templates|\.claude|ideas|facts|tests|evals)/[\w./-]*\w|[A-Z][A-Z0-9-]+\.md)(?![\w/*<{-])")
ROOT_DOCS = {"CLAUDE.md", "PLAN.md", "LESSONS.md", "LESSONS-CORE.md", "STANDARDS.md", "MAP.md", "VERSION.md"}
USECASE_RE =re.compile(r"(?i)\b(use (it )?(when|whenever|on|for|before|after|this)|load (when|on|before|whenever)|mandatory|before any|start of any)\b")


def tok(s): return len(s) // 4


class Report:
    def __init__(s, baseline): s.items, s.base = [], baseline
    def add(s, check, key, msg, soft=False):
        lvl = "WARN" if soft or f"{check}:{key}" in s.base else "ERROR"
        s.items.append(dict(level=lvl, check=check, key=key, msg=msg))
    def info(s, check, msg): s.items.append(dict(level="INFO", check=check, key="", msg=msg))


def frontmatter(t):
    m = re.match(r"^---\n(.*?)\n---\n", t, re.S); return (m.group(1), t[m.end():]) if m else ("", t)


def fm_field(fm, k):
    m = re.search(rf"^{k}:[ \t]*(.*)$", fm, re.M)
    if not m: return ""
    v = m.group(1).strip()
    if v in (">", "|", ">-", "|-", ""):
        body = []
        for ln in fm[m.end():].splitlines()[1:]:
            if ln[:1] in (" ", "\t"): body.append(ln.strip())
            else: break
        v = " ".join(body)
    return v.strip("\"'")


def refs(text):
    out = set()
    for m in PATH_RE.finditer(text):
        p = m.group(1).rstrip(".")
        if re.search(r"[<>{}*$]|SLUG|YYYY|\.\.\.", p): continue
        if "/" not in p and p not in ROOT_DOCS: continue   # a bare AUDIT.md is a per-project file, not a root doc
        out.add(p)
    return out


def exists(root, base, p):
    return (root / p).exists() or (base / p).exists() or (root / p.rstrip("/")).exists()


def check_always_on(root, R):
    files = [root / "CLAUDE.md"] if (root / "CLAUDE.md").exists() else []
    on_demand = []
    for p in sorted((root / ".claude/rules").glob("*.md")):
        fm, _ = frontmatter(p.read_text())
        (on_demand if re.search(r"^paths:", fm, re.M) else files).append(p)
        n = len(p.read_text().splitlines())
        if n > RULE_FILE_LINES_MAX: R.add("always-on", str(p.relative_to(root)), f"{p.relative_to(root)} {n} lines > {RULE_FILE_LINES_MAX}")
    chars = sum(len(p.read_text()) for p in files)
    listing = 0
    for p in sorted((root / ".claude/skills").glob("*/SKILL.md")):
        fm, _ = frontmatter(p.read_text()); listing += len(p.parent.name) + len(fm_field(fm, "description")[:1536]) + len(fm_field(fm, "when_to_use")) + 4
    total = tok("x" * (chars + listing))
    R.info("always-on", f"{total} tokens = files {tok('x' * chars)} ({len(files)} files) + skill listing {listing // 4} ({len(list((root / '.claude/skills').glob('*/SKILL.md')))} skills); {len(on_demand)} path-scoped rules; budget {ALWAYS_ON_TOKENS_MAX}")
    if total > ALWAYS_ON_TOKENS_MAX: R.add("always-on", "total", f"always-on {total} tokens > {ALWAYS_ON_TOKENS_MAX}: move detail behind a link or a path-scoped rule")
    c = root / "CLAUDE.md"
    if c.exists():
        t = c.read_text(); n = len(t.splitlines())
        if n > CLAUDE_MD_LINES_MAX: R.add("always-on", "CLAUDE.md:lines", f"CLAUDE.md {n} lines > {CLAUDE_MD_LINES_MAX}")
        if len(t) > CLAUDE_MD_CHARS_MAX: R.add("always-on", "CLAUDE.md:chars", f"CLAUDE.md {len(t)} chars > {CLAUDE_MD_CHARS_MAX}")
    return total


def check_skills(root, R):
    for p in sorted((root / ".claude/skills").glob("*/SKILL.md")):
        name = p.parent.name; t = p.read_text(); fm, body = frontmatter(t); d = fm_field(fm, "description")
        if not fm: R.add("skills", f"{name}:frontmatter", f"{name}: no YAML frontmatter"); continue
        if fm_field(fm, "name") and fm_field(fm, "name") != name: R.add("skills", f"{name}:name", f"{name}: name field != folder")
        if not d: R.add("skills", f"{name}:desc", f"{name}: no description")
        elif len(d) > SKILL_DESC_MAX: R.add("skills", f"{name}:desclen", f"{name}: description {len(d)} chars > {SKILL_DESC_MAX}")
        elif not USECASE_RE.search(d[:SKILL_USECASE_WINDOW]): R.add("skills", f"{name}:usecase", f"{name}: no 'Use when/on/before...' trigger in the first {SKILL_USECASE_WINDOW} chars of the description")
        n = len(t.splitlines())
        if n > SKILL_LINES_MAX: R.add("skills", f"{name}:lines", f"{name}: SKILL.md {n} lines > {SKILL_LINES_MAX}")
        if tok(t) > SKILL_TOKENS_MAX: R.add("skills", f"{name}:tokens", f"{name}: SKILL.md about {tok(t)} tokens > {SKILL_TOKENS_MAX}: split into references/")
        for f in sorted(p.parent.rglob("*")):        # bundled files: one level deep, TOC when long
            if not f.is_file() or f == p: continue
            rel = f.relative_to(p.parent)
            if f.suffix == ".md":
                ft = f.read_text(errors="ignore"); lines = ft.splitlines()
                if len(lines) > REF_TOC_LINES and not re.search(r"(?im)^#+\s*(contents|table of contents|toc)\b", "\n".join(lines[:40])):
                    R.add("skills", f"{name}:{rel}:toc", f"{name}/{rel}: {len(lines)} lines, no '## Contents' in the first 40 lines")
                for q in re.findall(r"\]\(([^)#\s]+\.md)\)", ft):
                    if (f.parent / q).exists() and (f.parent / q).resolve() != p.resolve():
                        R.add("skills", f"{name}:{rel}:nested", f"{name}/{rel} links {q}: references must be one level deep from SKILL.md")


def check_links(root, R):
    srcs = [root / "CLAUDE.md", root / "tools/CLAUDE.md", root / "LESSONS-CORE.md"] + sorted((root / ".claude/rules").glob("*.md")) + sorted((root / ".claude/skills").glob("*/SKILL.md"))
    n = 0
    for s in srcs:
        if not s.exists(): continue
        for p in sorted(refs(s.read_text())):
            n += 1
            if not exists(root, s.parent, p): R.add("links", f"{s.relative_to(root)}:{p}", f"{s.relative_to(root)} -> {p} (missing)")
    skills = {p.parent.name for p in (root / ".claude/skills").glob("*/SKILL.md")}
    for s in srcs:
        if not s.exists(): continue
        for k in sorted(set(re.findall(r"\b(rv-[a-z0-9-]+)\b", s.read_text())) - skills):
            R.add("links", f"{s.relative_to(root)}:skill:{k}", f"{s.relative_to(root)} names skill {k}, not in .claude/skills/ (untracked or global?)")
    R.info("links", f"{n} path references checked in {sum(1 for s in srcs if s.exists())} context files")


def check_map(root, R):
    mg = root / "tools/mapgen.py"
    if not mg.exists(): R.add("map", "mapgen", "tools/mapgen.py missing"); return
    import importlib.util
    spec = importlib.util.spec_from_file_location("mapgen_hc", mg); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    text, miss = m.build(); out = root / "MAP.md"
    if not out.exists() or out.read_text() != text: R.add("map", "stale", "MAP.md is stale: run python3 -I tools/mapgen.py")
    for x in miss: R.add("map", f"nodesc:{x}", f"{x}: no description for MAP.md")
    nohelp = sum(1 for ln in text.splitlines() if ln.endswith("(!help)"))
    R.info("map", f"MAP.md {len(text) // 4} tokens; {nohelp} tools tagged (!help)")


def check_tools(root, R):
    for p in sorted((root / "tools").iterdir()):
        if not p.is_file() or p.suffix not in (".py", ".sh", ".mjs"): continue
        src = p.read_text(errors="ignore")
        if p.suffix == ".py":
            try: d = ast.get_docstring(ast.parse(src))
            except SyntaxError: R.add("tools", f"{p.name}:syntax", f"{p.name}: does not parse"); continue
            ok = bool(d and d.strip().split("\n")[0].strip())
        else: ok = any(ln.startswith(("#", "//")) and not ln.startswith("#!") and len(ln.strip("#/ ")) > 8 for ln in src.splitlines()[:6])
        if not ok: R.add("tools", f"{p.name}:doc", f"{p.name}: no docstring/comment first line (MAP.md and agents read it)")


def check_lessons(root, R):
    f = root / "LESSONS.md"
    if not f.exists(): return
    lines = f.read_text().splitlines(); les = [(i + 1, ln) for i, ln in enumerate(lines) if ln.startswith("- ")]
    bad = [n for n, ln in les if not LESSON_RE.match(ln)]
    legacy = [n for n, ln in les if LESSON_RE.match(ln) and not CANON_RE.match(ln)]
    cont = sum(1 for ln in lines[2:] if ln.strip() and not ln.startswith("- ") and not ln.startswith("#"))
    for n in bad: R.add("lessons", f"L{n}:format", f"LESSONS.md L{n}: not '- YYYY-MM-DD [both|daily|realism] ...'")
    last = les[-1] if les else None
    if last and not CANON_RE.match(last[1]): R.add("lessons", f"L{last[0]}:last", f"LESSONS.md L{last[0]} (newest): use the canonical '- YYYY-MM-DD [tag] ' order")
    kb = f.stat().st_size // 1024
    R.info("lessons", f"{len(les)} lessons, {kb} KB (~{f.stat().st_size // 4} tokens); {len(legacy)} in legacy '[tag] date' order; {cont} continuation lines")
    if kb > LESSONS_KB_WARN: R.add("lessons", "size", f"LESSONS.md {kb} KB > {LESSONS_KB_WARN} KB: read LESSONS-CORE.md, rotate per the plan", soft=True)
    core = root / "LESSONS-CORE.md"
    if not core.exists(): R.add("lessons", "core:missing", "LESSONS-CORE.md missing (python3 -I tools/lessons.py core)"); return
    ct = core.read_text(); nl = len(ct.splitlines()); valid = {n for n, _ in les}
    if nl > LESSONS_CORE_LINES_MAX: R.add("lessons", "core:lines", f"LESSONS-CORE.md {nl} lines > {LESSONS_CORE_LINES_MAX}")
    if tok(ct) > LESSONS_CORE_TOKENS_MAX: R.add("lessons", "core:tokens", f"LESSONS-CORE.md {tok(ct)} tokens > {LESSONS_CORE_TOKENS_MAX}")
    cites = [int(x) for x in re.findall(r"\bL(\d{1,4})\b", ct)]
    for n in sorted(set(cites) - valid): R.add("lessons", f"core:L{n}", f"LESSONS-CORE.md cites L{n}: not a lesson line in LESSONS.md (lines moved?)")
    newer = [n for n, ln in les if n > max(cites or [0])]
    R.info("lessons", f"LESSONS-CORE.md {nl} lines, {tok(ct)} tokens, {len(set(cites))} cited; {len(newer)} lessons newer than its last cite")
    if len(newer) > CORE_STALE_MAX: R.add("lessons", "core:stale", f"{len(newer)} lessons since LESSONS-CORE.md's last cite > {CORE_STALE_MAX}: re-curate (tools/lessons.py core --new)", soft=True)


def check_evals(root, R):
    f = root / "evals/tasks.json"
    if not f.exists(): R.add("evals", "missing", "evals/tasks.json missing", soft=True); return
    try: ts = json.loads(f.read_text())["tasks"]
    except Exception as e: R.add("evals", "json", f"evals/tasks.json does not parse: {e}"); return
    if len(ts) < EVAL_TASKS_MIN: R.add("evals", "count", f"{len(ts)} eval tasks < {EVAL_TASKS_MIN}")
    ids = set()
    for t in ts:
        k = t.get("id", "?")
        for need in ("id", "prompt", "answer", "max_calls"):
            if need not in t: R.add("evals", f"{k}:{need}", f"task {k}: no {need}")
        if k in ids: R.add("evals", f"{k}:dup", f"task {k}: duplicate id")
        ids.add(k)
        a = t.get("answer", {})
        try: re.compile(a.get("regex", ""))
        except re.error: R.add("evals", f"{k}:regex", f"task {k}: answer regex does not compile")
        src = a.get("source", "")
        if src and not (root / re.split(r"[\s:,]", src)[0]).exists(): R.add("evals", f"{k}:source", f"task {k}: source {src} missing (answer may be stale)")
    R.info("evals", f"{len(ts)} tasks; run per evals/README.md, score with tools/evalscore.py")


# words that must not appear in a shareable tree (assembled from pieces so this file does not trip its own check)
_BANNED = ["toa" + "npd", "tho" + "mas", "mina" + "mi", "ec" + "vision", "tail" + "98d0c2", "second" + "brain", "tiktok" + "-studio", "~/." + "mina" + "mi", "qik" + "ify"]
_SKIP_DIRS = {".git", "projects", "local", "node_modules", "__pycache__", "camera-grammar", ".playwright-mcp", "inbox"}
def check_portable(root, R):
    """PORTABLE: no trace of a previous owner, machine or product in any text file (projects/, local/, .git, research/camera-grammar/ are exempt)."""
    rx = re.compile("|".join(re.escape(w) for w in _BANNED), re.I)
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in _SKIP_DIRS]
        for f in files:
            if f in ("settings.local.json", ".env", "activate.sh"): continue   # machine-generated, gitignored
            p = Path(d) / f
            try:
                raw = p.read_bytes()
                if b"\0" in raw[:4096]: continue
                txt = raw.decode("utf-8", "ignore")
            except Exception: continue
            for i, line in enumerate(txt.splitlines(), 1):
                m = rx.search(line)
                if m: R.add("portable", f"{p.relative_to(root)}:{i}", f"{p.relative_to(root)}:{i}: contains '{m.group(0)}'")

CHECKS = [check_always_on, check_skills, check_links, check_map, check_tools, check_lessons, check_evals, check_portable]


def run(root, baseline):
    R = Report(baseline)
    for c in CHECKS:
        try: c(root, R)
        except Exception as e: R.add(c.__name__[6:], "crash", f"{c.__name__} crashed: {type(e).__name__}: {e}")
    return R


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=str(pathlib.Path(__file__).resolve().parent.parent))
    ap.add_argument("--verbose", action="store_true"); ap.add_argument("--json", action="store_true"); ap.add_argument("--baseline", action="store_true")
    a = ap.parse_args(argv); root = pathlib.Path(a.root).resolve()
    bf = root / "tools/harnesscheck.baseline.json"
    base = set(json.loads(bf.read_text())["known"]) if bf.exists() else set()
    R = run(root, base)
    if a.baseline:
        known = sorted(f"{i['check']}:{i['key']}" for i in R.items if i["level"] in ("ERROR", "WARN") and i["key"] and i["key"] != "size")
        bf.write_text(json.dumps({"note": "known violations at baseline time: reported as WARN, not ERROR. Fix them; never add new ones.", "known": known}, indent=1) + "\n")
        print(f"wrote {bf.relative_to(root)} ({len(known)} known violations)"); return 0
    if a.json: print(json.dumps(R.items, indent=1)); return 1 if any(i["level"] == "ERROR" for i in R.items) else 0
    out = []
    for c in dict.fromkeys(i["check"] for i in R.items):
        its = [i for i in R.items if i["check"] == c]
        for i in [i for i in its if i["level"] == "INFO"]: out.append(f"INFO  {c}: {i['msg']}")
        for lvl in ("ERROR", "WARN"):
            bad = [i for i in its if i["level"] == lvl]
            if not bad: continue
            show = bad if a.verbose else bad[:SHOW]
            out.append(f"{lvl:5} {c}: {len(bad)}" + "".join(f"\n        {i['msg'][:150]}" for i in show) + ("" if len(show) == len(bad) else f"\n        ... +{len(bad) - len(show)} more (--verbose)"))
    ne = sum(i["level"] == "ERROR" for i in R.items); nw = sum(i["level"] == "WARN" for i in R.items)
    lines = "\n".join(out).split("\n")
    if len(lines) > MAX_LINES - 1: lines = [l for l in lines if not l.startswith("INFO")]            # INFO first
    if len(lines) > MAX_LINES - 1: hidden = len(lines) - (MAX_LINES - 2); lines = lines[:MAX_LINES - 2] + [f"... {hidden} more lines (--verbose)"]
    print("\n".join(lines)); print(f"{'FAIL' if ne else 'PASS'}: {ne} errors, {nw} warnings (baseline {len(base)} known)")
    return 1 if ne else 0


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
