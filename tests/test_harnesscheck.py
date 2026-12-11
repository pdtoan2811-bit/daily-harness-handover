#!/usr/bin/env python3 -I
"""test_harnesscheck: the harness linter catches each violation kind on a synthetic repo, passes a clean one, needs no network; evalscore and lessons.py core work."""
import contextlib, importlib.util, io, json, pathlib, shutil, socket, subprocess, sys, tempfile
R = pathlib.Path(__file__).resolve().parent.parent


def load(name):
    sp = importlib.util.spec_from_file_location(name, R / f"tools/{name}.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


H = load("harnesscheck"); E = load("evalscore")
fails = []
def ok(cond, msg):
    if not cond: fails.append(msg)


def repo(tmp, *, desc="Do X. Use when the user asks for X.", skill_lines=5, claude="# C\nshort\n", lessons=None, core="# core\n- rule (L3)\n", extra=None):
    (tmp / ".claude/skills/demo").mkdir(parents=True); (tmp / ".claude/rules").mkdir(parents=True); (tmp / "tools").mkdir(); (tmp / "research").mkdir(); (tmp / "projects").mkdir(); (tmp / "evals").mkdir()
    (tmp / ".claude/skills/demo/SKILL.md").write_text(f"---\nname: demo\ndescription: {desc}\n---\n" + "line\n" * skill_lines)
    (tmp / ".claude/rules/r.md").write_text("# rule\n- see `tools/good.py`\n")
    (tmp / "CLAUDE.md").write_text(claude)
    (tmp / "tools/good.py").write_text('"""good: does a thing."""\nimport argparse\n')
    shutil.copy(R / "tools/mapgen.py", tmp / "tools/mapgen.py")
    (tmp / "LESSONS.md").write_text(lessons if lessons is not None else "# L\nFormat\n- 2026-12-11 [both] a lesson - evidence\n")
    (tmp / "LESSONS-CORE.md").write_text(core)
    (tmp / "evals/tasks.json").write_text(json.dumps({"tasks": [{"id": f"t{i}", "prompt": "p", "answer": {"regex": "x", "source": "CLAUDE.md"}, "max_calls": 2} for i in range(H.EVAL_TASKS_MIN)]}))
    for k, v in (extra or {}).items(): (tmp / k).parent.mkdir(parents=True, exist_ok=True); (tmp / k).write_text(v)
    m = load("mapgen"); m.R = tmp; (tmp / "MAP.md").write_text(m.build()[0])   # fresh map for this fake root
    return tmp


def errs(tmp, base=()):
    # mapgen inside the fake repo resolves R from its own file location, so MAP checks see the fake root
    rep = H.run(tmp, set(base)); return [f"{i['check']}:{i['key']}" for i in rep.items if i["level"] == "ERROR"], rep


def case(**kw):
    d = pathlib.Path(tempfile.mkdtemp()); return repo(d, **kw)


# no network: block sockets while the linter runs
real = socket.socket
class NoNet(socket.socket):
    def connect(self, *a): raise AssertionError("harnesscheck touched the network")
socket.socket = NoNet
try:
    e, _ = errs(case()); ok(e == [], f"clean repo should pass, got {e}")
    e, _ = errs(case(desc="x" * 1100)); ok("skills:demo:desclen" in e, f"long description not caught: {e}")
    e, _ = errs(case(desc="Builds sheets of many kinds for the whole pipeline in detail and nothing else at all")); ok("skills:demo:usecase" in e, f"missing use-case not caught: {e}")
    e, _ = errs(case(skill_lines=H.SKILL_LINES_MAX + 5)); ok("skills:demo:lines" in e, f"long SKILL.md not caught: {e}")
    e, _ = errs(case(claude="# C\n" + "x" * (H.CLAUDE_MD_CHARS_MAX + 10) + "\n"));
    ok("always-on:CLAUDE.md:chars" in e, f"CLAUDE.md char cap not caught: {e}")
    e, _ = errs(case(claude="# C\n" + ("y" * 120 + "\n") * 100)); ok("always-on:total" in e, f"always-on budget not caught: {e}")
    e, _ = errs(case(claude="# C\nsee `tools/missing.py` and `research/GONE.md`\n")); ok("links:CLAUDE.md:tools/missing.py" in e and "links:CLAUDE.md:research/GONE.md" in e, f"dead links not caught: {e}")
    e, _ = errs(case(claude="# C\nper project `AUDIT.md`, `templates/x-<slug>/` and `edit/vref_<G>.mp4`\n")); ok(not [x for x in e if x.startswith("links")], f"placeholders/bare names flagged: {e}")
    e, _ = errs(case(lessons="# L\n- no date here [both]\n- 2026-12-11 [both] ok\n")); ok("lessons:L2:format" in e, f"bad lesson not caught: {e}")
    e, _ = errs(case(lessons="# L\n- 2026-12-11 [both] ok\n- [daily] 2026-12-11 legacy order last\n")); ok("lessons:L3:last" in e, f"newest legacy order not caught: {e}")
    e, _ = errs(case(core="- rule (L99)\n")); ok("lessons:core:L99" in e, f"dead core cite not caught: {e}")
    e, _ = errs(case(extra={"tools/nodoc.py": "import os\n"})); ok("tools:nodoc.py:doc" in e, f"missing docstring not caught: {e}")
    t = case(); (t / "tools/new.py").write_text('"""new: x."""\n'); e, _ = errs(t); ok("map:stale" in e, f"stale MAP not caught: {e}")
    t = case(extra={".claude/skills/demo/ref.md": "# r\n" + "x\n" * 120}); e, _ = errs(t); ok("skills:demo:ref.md:toc" in e, f"missing TOC not caught: {e}")
    t = case(extra={".claude/skills/demo/a.md": "# a\nsee [b](b.md)\n", ".claude/skills/demo/b.md": "# b\n"}); e, _ = errs(t); ok("skills:demo:a.md:nested" in e, f"nested reference not caught: {e}")
    e, rep = errs(case(desc="x" * 1100), base={"skills:demo:desclen"}); ok(e == [] and any(i["level"] == "WARN" for i in rep.items), "baseline should turn a known violation into WARN")
    # the real repo: runs, prints <= 25 lines
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): H.main([])
    ok(len(buf.getvalue().splitlines()) <= 25, f"real-repo output {len(buf.getvalue().splitlines())} lines > 25")
finally:
    socket.socket = real

# evalscore: reference answers score full marks, blanks score zero
tasks = json.loads((R / "evals/tasks.json").read_text())["tasks"]
ref = json.loads((R / "evals/reference_results.json").read_text())["results"]
rows, extra = E.score(tasks, ref); ok(all(r["ok"] for r in rows) and not extra, f"reference answers fail: {[r for r in rows if not r['ok']][:3]}")
rows, _ = E.score(tasks, [{"id": t["id"], "answer": "", "calls": 1} for t in tasks]); ok(not any(r["ok"] for r in rows), "blank answers should all fail")
ok(len(tasks) >= 15, "fewer than 15 eval tasks")

# lessons.py core: whole file, one section, --new
for args, want in ((["core"], "## 5. Camera"), (["core", "camera"], "shotplan"), (["core", "--new"], "lessons after L")):
    out = subprocess.run([sys.executable, "-I", str(R / "tools/lessons.py"), *args], capture_output=True, text=True).stdout
    ok(want in out, f"lessons.py {' '.join(args)} missing {want!r}")

print("harnesscheck tests: " + ("OK" if not fails else f"{len(fails)} FAIL: " + " | ".join(fails[:4]))); sys.exit(1 if fails else 0)
