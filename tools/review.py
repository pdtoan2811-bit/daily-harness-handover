#!/usr/bin/env python3
"""review.py - the owner's review page: READ and preview each stage, then approve or ask for changes. Local, free, stdlib only.

  python3 -I tools/review.py serve SLUG [--port 8770]     http://127.0.0.1:8770
Look: the kit's static HTML edition (tools/review-assets: core.css + flat pack + Button/Pill/Callout/Eyebrow), light ground.
He reads rendered cards, tables and timelines; the raw markdown/prompt text that feeds the AI workflow stays one click away
("AI-gen payload", with Copy). Stages and gates: tools/gate.py. Comments also go to projects/S/reviews/comments.jsonl.
"""
import sys, os, json, glob, subprocess, html, re, mimetypes, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hconf
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
HERE = os.path.dirname(os.path.abspath(__file__)); BASE = os.path.join(HERE, "..", "projects"); ASSETS = os.path.join(HERE, "review-assets")
STAGES = [("topic", "Topic and story", "Is this worth making? The idea, the trope, the 40 seconds, the real data. Nothing is drawn or spent before this is approved."),
          ("script", "Script and shot list", "Read it like a viewer: the story, the cuts, the lines."),
          ("prompts", "Prompts", "What the AI will be told, shot by shot."),
          ("moodboard", "Storyboard + Moodboard", "Every shot in order on one board (drawn panels and the real screens between them), the B&W sheets, plus the look. The board is story intent: the cameras are measured in the next step, the 3D animatic, which wins where they differ."),
          ("3d", "3D blockout + animatic", "The room and every camera in 3D, before any asset or take is bought. Watch each shot from its real camera, comment on what is wrong, approve when every camera shows what the script says. Free."),
          ("assets", "Assets", "Character, place and prop stills the takes will be built from."),
          ("takes", "Takes", "The generated clips and what they cost."),
          ("edit", "Edit and post", "Cut, voice, music, captions.")]
UNLOCK = {"topic": "Approving locks the story and unlocks the script and shot list (free).", "script": "Approving locks the script and unlocks prompts (free).", "prompts": "Approving unlocks MOODBOARD images (few credits).",
          "moodboard": "Approving unlocks the 3D blockout and animatic (free).", "3d": "Read skill rv-asset-bible first. Render the 3D Blender layout sheet (`python3 -I kit3d/build.py projects/{slug}/assets/blockout/stage.py --blender`, 0 cr -> `assets/blockout/layout_sheet.png`) BEFORE writing `assets/asset-prompts.md`. Every room/location sheet MUST bind `IMAGES: assets/blockout/layout_sheet.png` (repaint the 3D angles, never freehand text-to-image). Every one-off character sheet MUST use the 3-panel layout (left: close-up face | middle: headless neck-down front outfit | right: head + outfit from behind). Every @tag defined in prompts/g_*.md (including background crowds if recurring) gets a line in coverage.md '## REFERENCE MAP' (@tag -> file), every handled object (each I<n>) sits on a PROP SHEET (each object in its states, neutral ground) and every sheet has a prompt in assets/asset-prompts.md; python3 -I tools/covcheck.py {slug} --plan must pass. Then make the stills via tools/assetgen.py {slug} --yes (DEFAULT --backend agy: Banana 3, 0 Higgsfield cr; pass --backend hf for Higgsfield seedream_5_5 / gpt_image_2_6 repaint + quote/ledger rung R1). One-off project outfits go in projects/{slug}/assets/people/ (never overwrite ideas/cast/). Save in projects/{slug}/assets/, then stop for his review.",
          "takes": "Approving unlocks voice, music and posting.", "edit": "Approving means ready to post."}
GROUP = {"A": ("AI take A", "var(--k-accent)"), "B": ("AI take B", "#6c7bd6"), "C": ("AI take C", "#c9863a"), "D": ("AI take D", "#b5577a"), "E": ("AI take E", "#7a8f3a"), "T": ("AI take T (behind the glass)", "#3a9c8a"), "I": ("Real page", "var(--k-ink)")}
NEXT = {
 "topic": "FIRST write the talk as one continuous scene in story.md ## DIALOGUE (research/DIGEST-dialogue.md: WANT line, every line a [verb], 45-75 words, the turn in his own words, a fresh listen-only agent test) and pass tools/dialcheck.py {slug}; SECOND plan the shot grammar with skill camera-direction (`python3 -I tools/shotplan.py --type <scene> --duration <s> --brief --fit`, record `SHOTPLAN: <type>` in brief.md and follow its beat sizes, angles, lenses and moves); THEN write projects/{slug}/brief.md from the approved story.md + shotplan with every shot timed from its line, intercut by the weave-film skill (question on a face -> the real screen -> the reaction, a content match cut into every real screen, never two real screens in a row, the rival store anonymised: Source brand (never shown) in Facts allowed) (rv-brief: the shot list with seconds, picture, camera, move, emotion, line; Facts allowed = the real data in story.md), run tools/shotcheck.py {slug} until it passes and tools/storycheck.py {slug}, then stop for his review. No credits.",
 "script": "REFERENCE FIRST (research/DIGEST-reference-first.md): for every interaction and the room light pull real refs with tools/refboard.py {slug} search|add (Pexels, film stills via Google/film-grab in Playwright, Pinterest via the harness), sheet, write the observation and pick >=3 (refboard.py pick), add REF lines to coverage.md; refboard.py check must pass. Then write the coverage plan (assets/coverage.md) in the observations' words, the prompts for AI groups A, B and C, the storyboard sheet prompts (prompts/storyboard.md, one sheet of <=5 panels per call, panel = prompt shot) and the moodboard image prompts (prompts/moodboard.md) into projects/{slug}/prompts/, run tools/preflight.py on each, fix any ERROR, then stop. No credits.",
 "prompts": "Make the storyboard + moodboard via tools/boardgen.py {slug} --yes (DEFAULT --backend agy: Banana 3, 0 Higgsfield cr — storyboard sheets 16:9 + ONE hero moodboard still 9:16 with picked refs and @cast tags; pass --backend hf to switch back to Higgsfield gpt_image_2_6 + 6x soul_cinematic, which requires hfgen quote, ledger rung M, and the owner approval if over spend_cap_credits {cap}). Then, free: a subagent QCs every sheet against the panel map; fix panel numbers with tools/relabel_sheet.py (never re-roll for numbers); write edit/inserts.json labels for the real screens; build tools/fullboard.py {slug} (all shots in order, intercut check) and stop for his review.",
 "moodboard": "Build the 3D blockout and live animatic (free, 0 credits; skill rv-blockout, read its order first): coverage words are already in assets/coverage.md; write `## BLOCKOUT` rows (set boxes, one CAM per shot id from its move words, SEE/AT checks), assets/blockout/animatic.json (people with pose and hand targets, props, shots), run `python3 -I tools/blockcheck.py {slug} --table` until exit 0, then `python3 -I tools/blockout.py {slug} local` (Blender renders, 0 cr), `python3 -I tools/animatic_hf.py {slug}` and serve it with `python3 -I tools/studio.py {slug} --dir hf_animatic --port 3016` (comment mode lands in this chat). Post the preview link and STOP for his comments; a fix = edit animatic.json and rerun (~1 s). No credits.",
 "3d": "Make the asset stills (character, place, props) from the approved moodboard and the approved 3D blockout via tools/assetgen.py {slug} --yes (DEFAULT --backend agy: Banana 3, 0 Higgsfield cr; pass --backend hf for Higgsfield seedream_5_5 / gpt_image_2_6 repaint + quote/ledger rung R1). First: every @tag defined in prompts/g_*.md gets a line in coverage.md '## REFERENCE MAP' (@tag -> file), every handled object (each I<n>) sits on a PROP SHEET (each object in its states, neutral ground) and every sheet has a prompt in assets/asset-prompts.md; python3 -I tools/covcheck.py {slug} --plan must pass. One-off project outfits go in projects/{slug}/assets/people/ (never overwrite ideas/cast/). Save in projects/{slug}/assets/, then stop for his review.",
 "assets": "Build the takes with Seedance 2.5 DRAFT 480p (rung R3; never Seedance 2.0 / R2, owner, 2026-12-05), one change per attempt: rv-slop-gate must say GO first, quote, ledger line, stay within spend_cap_credits ({cap}) else ask the owner. Save in projects/{slug}/takes/, then stop for his review.",
 "takes": "Assemble the edit: cut, voice (ask before ElevenLabs spend), music, captions; write projects/{slug}/edl.md and a preview, then stop for his review.",
 "edit": "Ready to post: book through the existing US-channel flow (dry run first, one call at a time), and report the slot."}
slug = sys.argv[2]; port = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else 8770
D = os.path.join(BASE, slug)
esc = html.escape
def gate(*a): return subprocess.run([sys.executable, "-I", os.path.join(HERE, "gate.py"), *a], capture_output=True, text=True)
def files(*pats): return sorted(f for p in pats for f in glob.glob(os.path.join(D, p), recursive=True) if "/_" not in os.path.relpath(f, D).replace(os.sep, "/").join(["/", ""]))
def rel(f):
    try: v = int(os.path.getmtime(f))
    except OSError: v = 0
    return "/f/" + os.path.relpath(f, D) + "?v=" + str(v)  # mtime: a regenerated image never shows the cached old file (thumb or zoom)
def rd(f): return open(f, encoding="utf-8").read() if os.path.exists(f) else ""

# ---------- tiny markdown -> html (headings, paragraphs, lists, tables, bold, italics, code) ----------
def inline(t):
    t = esc(t)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t); t = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", t)
    return re.sub(r"(?<![\w*])\*([^*]+)\*(?!\w)", r"<i>\1</i>", t)
def md(t, h_offset=2):
    out, lines, i = [], t.splitlines(), 0
    while i < len(lines):
        l = lines[i]
        if l.strip().startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]):
            hdr = [c.strip() for c in l.strip().strip("|").split("|")]; i += 2; rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")]); i += 1
            out.append('<div class="tbl"><table><thead><tr>' + "".join(f"<th>{inline(c)}</th>" for c in hdr) + "</tr></thead><tbody>" +
                       "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows) + "</tbody></table></div>"); continue
        m = re.match(r"^(#{1,4})\s+(.*)", l)
        if m: n = min(6, len(m.group(1)) + h_offset); out.append(f"<h{n}>{inline(m.group(2))}</h{n}>"); i += 1; continue
        if re.match(r"^\s*[-*]\s+", l):
            items = []
            while i < len(lines) and re.match(r"^\s*[-*]\s+", lines[i]): items.append(re.sub(r"^\s*[-*]\s+", "", lines[i])); i += 1
            out.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in items) + "</ul>"); continue
        if l.strip(): 
            para = [l]; i += 1
            while i < len(lines) and lines[i].strip() and not re.match(r"^(#|\s*[-*]\s|\s*\|)", lines[i]): para.append(lines[i]); i += 1
            out.append(f"<p>{inline(' '.join(para))}</p>"); continue
        i += 1
    return "\n".join(out)
def section(t, name):
    m = re.search(rf"^##\s+{name}.*?\n(.*?)(?=\n##\s|\Z)", t, re.S | re.M | re.I)
    return m.group(1).strip() if m else ""
def mdview(raw):
    return f'<div class="md" data-md="{esc(raw, quote=True)}"></div>'
def payload(raw, label="AI-gen payload (raw, exactly what the workflow reads)"):
    return f'<details class="raw"><summary>{label}</summary><button class="copy" onclick="cp(this)">Copy</button><pre>{esc(raw)}</pre></details>'

# ---------- stage bodies ----------
VK = {"TAKE": ("voiced in the take", "#1c8a5a"), "VO": ("ElevenLabs", "#3a5bd9"), "EAR": ("retired tag", "#c4452f"), "CARD": ("On-screen text", "#555"), "SFX": ("Take sound", "#8a8f8b"), "?": ("source not tagged", "#c4452f")}
def vtag(v):
    lab, col = VK.get(v["kind"], (v["kind"], "#555"))
    if v.get("src"): lab += f" · carried from shot {v['src']}"
    return f'<em class="vt" style="background:{col}">{esc(((v["who"] + " · ") if v["who"] and v["who"] != "?" else "") + lab)}</em>'
def vlines(x):
    vs = x.get("voice", [])
    if not vs: return '<p class="mute">Silence</p>'
    return "".join((f'<p class="mute">{vtag(v)} {esc(v["text"])}</p>' if v["kind"] == "SFX" else f'<blockquote>{vtag(v)}<br>{esc(v["text"])}</blockquote>') for v in vs)
def talk_body():
    st = rd(os.path.join(D, "story.md"))
    m = re.search(r"^## DIALOGUE\b[^\n]*\n(.*?)(?=^## |\Z)", st, re.S | re.M)
    if not m: return '<div class="k-callout-x bad">No dialogue yet: the talk is written first, as one scene (story.md ## DIALOGUE).</div>'
    sec = m.group(1)
    r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "dialcheck.py"), slug], capture_output=True, text=True)
    want = re.search(r"^WANT:\s*(.+)$", sec, re.M); lt = re.search(r"^LISTEN TEST:\s*(.+)$", sec, re.M); vt = re.search(r"^VALUE TEST:\s*(.+)$", sec, re.M)
    vals = re.findall(r"^VALUE:\s*(.+?)\s*->\s*line\s*(\d+)", sec, re.M)
    out = ""
    for ln in sec.splitlines():
        x = ln.strip()
        if not x.startswith("- "): continue
        x = x[2:]
        lm = re.match(r"([\w-]+)\s*\[([^\]]+)\]\s*(?:\(([^)]*)\)\s*)?:\s*\"(.+)\"\s*$", x)
        if lm: out += f'<div class="tl"><b>{esc(lm.group(1).replace("antagonist_1","Smiley").title())}</b><em class="k-pill">{esc(lm.group(2))}</em>{f'<i>({esc(lm.group(3))})</i>' if lm.group(3) else ''}<p>“{esc(lm.group(4))}”</p></div>'
        else: out += f'<div class="tl beat"><i>{esc(x)}</i></div>'
    ok = r.returncode == 0
    stat = r.stdout.strip().splitlines()[0] if r.stdout.strip() else ""
    sm = re.match(r"(\d+) lines, (\d+) words, median ([\d.]+), speakers (\{.*\})", stat)
    if sm:
        sp = " · ".join(f"{k.replace('antagonist_1','Smiley').title()} {v}" for k, v in re.findall(r"'([\w-]+)': (\d+)", sm.group(4)))
        stat = f"{sm.group(1)} lines · {sm.group(2)} words · median {float(sm.group(3)):g} words a line · {sp}"
    stat = esc(stat)
    errs = "".join(f"<li>{esc(e[7:])}</li>" for e in r.stdout.splitlines() if e.startswith("ERROR"))
    return f'''<h4 class="sub">The talk, as one scene (written before the shots)</h4>
<div class="chks talkchk"><div class="chk {"ok" if ok else "bad"}"><span>{"Pass" if ok else "Fail"}</span><b>Dialogue rules</b><em>{stat}</em><small>research/DIGEST-dialogue.md</small></div></div>{f'<ul class="errs">{errs}</ul>' if errs else ''}
<div class="talkmeta">{f'<p class="meta"><b>Want</b> {esc(want.group(1))}</p>' if want else ''}{f'<p class="meta"><b>Listen-only test</b> {esc(lt.group(1))}</p>' if lt else ''}{f'<p class="meta"><b>Value test</b> {esc(vt.group(1))}</p>' if vt else ''}{('<p class="meta"><b>What the product gives, line by line</b></p><ul class="vals">' + "".join(f"<li>{esc(v)} → line {n}</li>" for v, n in vals) + '</ul>') if vals else ''}</div>
<div class="talk">{out}</div>'''

def script_body():
    t = rd(os.path.join(D, "brief.md"))
    if not t: return '<p class="empty">No brief.md yet.</p>'
    r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "shotcheck.py"), slug, "--json"], capture_output=True, text=True)
    try: j = json.loads(r.stdout)
    except Exception: return f'<div class="k-callout-x bad">shotcheck could not read the shot list.</div>{payload(t)}'
    L = j["limits"]; rows = j["rows"]; dur = j["dur"]
    def chk(label, val, rule, ok): return f'<div class="chk {"ok" if ok else "bad"}"><span>{"Pass" if ok else "Fail"}</span><b>{label}</b><em>{val}</em><small>{rule}</small></div>'
    longest = max(r_["b"] - r_["a"] for r_ in rows)
    checks = (chk("Cut rhythm", f'{j["avg"]} s per shot', f'limit {L["avg"]} s · {j["shots"]} shots in {dur:.0f} s', j["avg"] <= L["avg"]) +
              chk("Longest shot", f"{longest:.1f} s", f'limit {L["max_shot"]} s', longest <= L["max_shot"]) +
              chk("Real-page cuts", f'{j["inserts"]:.0%}', f'at least {L["insert_min"]:.0%}', j["inserts"] >= L["insert_min"]) +
              chk("Speech pace", f'{j["wps"]} words/s', f'limit {L["wps"]} · {j["words"]} words', j["wps"] <= L["wps"]) +
              chk("Camera, move, emotion", "all shots" if not any("no camera" in e or "no emotion" in e or "camera movement" in e for e in j["errors"]) else "missing", "every generated shot names them", not any("no camera" in e or "no emotion" in e or "camera movement" in e for e in j["errors"])) +
              chk("Numbers are sourced", "all" if not any("not in Facts" in e for e in j["errors"]) else "missing", "every number is in Facts allowed", not any("not in Facts" in e for e in j["errors"])))
    errs = "".join(f"<li>{esc(e)}</li>" for e in j["errors"])
    bar = "".join(f'<button class="seg g{x["g"]}" data-n="{x["n"]}" style="flex:{x["b"]-x["a"]}" title="Shot {x["n"]} · {x["a"]:g} to {x["b"]:g} s"></button>' for x in rows)
    ticks = "".join(f"<span>{s}s</span>" for s in range(0, int(dur) + 1, 10))
    legend = "".join(f'<span class="lg"><i class="g{k}"></i>{v[0]}</span>' for k, v in GROUP.items())
    cards = "".join(f'''<article class="shot g{x["g"]}" id="shot-{x["n"]}" data-g="{x["g"]}"><header><b>{x["n"]:02d}</b><span>{x["a"]:g} to {x["b"]:g} s</span><em class="k-pill gp g{x["g"]}">{GROUP.get(x["g"], ("AI take " + x["g"], "#888"))[0]}</em></header>
<p class="pic">{esc(x["pic"])}</p>{''.join(f'<p class="meta"><b>{lab}</b> {esc(x.get(k,""))}</p>' for k, lab in (("cam","Camera"),("move","Move"),("emo","Emotion")) if x.get(k))}{vlines(x)}</article>''' for x in rows)
    spoken = "".join(f'<li><span>{x["a"]:g}s</span><div>{vtag(v)} {esc(v["text"])}</div></li>' for x in rows for v in x.get("voice", []) if v["kind"] != "SFX")
    kinds = sorted({v["kind"] for x in rows for v in x.get("voice", [])} - {"SFX", "CARD"}); who = sorted({v["who"] for x in rows for v in x.get("voice", []) if v["who"] and v["who"] != "?"})
    checks += chk("Voices", ("original, in the takes" if kinds == ["TAKE"] else "some ElevenLabs" if "VO" in kinds else "not tagged" if not kinds or "?" in kinds else "check tags"), (", ".join(who) or "legacy brief") + " · TAKE = the take's own voice, VO = ElevenLabs", bool(who) and "?" not in kinds and "EAR" not in kinds)
    idea = section(t, "Idea") or section(t, "Cut density")
    facts = section(t, "Facts allowed")
    chars = section(t, "Characters")
    head = re.search(r"^#\s+(.*)", t, re.M)
    return f'''<div class="lead"><h3>{esc(head.group(1) if head else slug)}</h3>{md(idea)}</div>
{talk_body()}
<h4 class="sub">Does the cut meet the rules?</h4><div class="chks">{checks}</div>{f'<ul class="errs">{errs}</ul>' if errs else ''}
<h4 class="sub">The cut, second by second</h4><div class="timeline">{bar}</div><div class="ticks">{ticks}</div><div class="legend">{legend}</div>
{('<h4 class="sub">Characters and how they are dressed</h4>' + md(chars)) if chars else '<div class="k-callout-x bad">No Characters section yet.</div>'}
<h4 class="sub">Every shot</h4><div class="filters">{"".join(f'<button class="f" onclick="flt(\'{k}\',this)">{v[0]}</button>' for k, v in GROUP.items())}<button class="f on" onclick="flt(\'\',this)">All</button></div><div class="shots">{cards}</div>
<h4 class="sub">What the viewer hears, in order</h4><ol class="spoken">{spoken}</ol>
{('<h4 class="sub">Facts the lines may use</h4>' + md(facts)) if facts else ''}
<details class="full" open><summary>Read the full brief</summary>{mdview(t)}</details>
{payload(t, "Raw brief for the AI workflow (not for reading)")}'''

def prompts_body():
    fs = files("prompts/*.md", "prompts/*.txt")
    if not fs: return '<p class="empty">No prompts yet. They land in projects/&lt;slug&gt;/prompts/ and appear here for approval before any image is made.</p>'
    out = ""
    # Reference first (owner, 2026-12-05): the real refs each staged action and the light follow, shown before the prompts
    for sh in files("refs/*/sheet.jpg"):
        t = os.path.basename(os.path.dirname(sh)); ob = os.path.join(os.path.dirname(sh), "observation.md")
        out += f'<h4 class="sub">Real references: {esc(t)}</h4><figure><img loading="lazy" src="{rel(sh)}" onclick="lb(this.src)" style="max-width:100%"></figure>'
        out += mdview(rd(ob)) if os.path.exists(ob) else '<p class="empty">No observation yet (refboard.py pick … --why).</p>'
    cv = os.path.join(D, "assets", "coverage.md")
    if os.path.exists(cv):
        raw = rd(cv); out += f'<h4 class="sub">Coverage plan (rooms, cameras, people)</h4>{mdview(raw)}{payload(raw, "Raw coverage plan (not for reading)")}'
    for f in fs:
        raw = rd(f)
        out += f'<h4 class="sub">{esc(os.path.basename(f))}</h4>{mdview(raw)}{payload(raw, "Raw prompt for the AI workflow (not for reading)")}'
    return out

def grid(pats, empty):
    fs = files(*pats)
    if not fs: return f'<p class="empty">{empty}</p>'
    return '<div class="grid">' + "".join(f'<figure><img loading="lazy" src="{rel(f)}" onclick="lb(this.src)"><figcaption>{esc(os.path.relpath(f, D))}</figcaption></figure>' for f in fs) + "</div>"

def takes_body():
    vs = files("takes/*.mp4")
    v = ('<div class="grid vids">' + "".join(f'<figure><video controls preload="none" src="{rel(f)}"></video><figcaption>{esc(os.path.basename(f))}</figcaption></figure>' for f in vs) + "</div>") if vs else '<p class="empty">No takes yet.</p>'
    led = rd(os.path.join(D, "ledger.csv"))
    tbl = ""
    if led.strip():
        rows = [r.split(",") for r in led.strip().splitlines()]
        tbl = '<h4 class="sub">Credit ledger</h4><div class="tbl"><table><thead><tr>' + "".join(f"<th>{esc(c)}</th>" for c in rows[0]) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in r) + "</tr>" for r in rows[1:]) + "</tbody></table></div>"
    return v + tbl

def edit_body():
    fin = files("final*.mp4"); e = rd(os.path.join(D, "edl.md"))
    return (f'<video controls src="{rel(fin[0])}" class="final"></video>' if fin else "") + (f'{mdview(e)}{payload(e, "Raw EDL for the AI workflow (not for reading)")}' if e else '<p class="empty">No edl.md yet.</p>')

def topic_body():
    t = rd(os.path.join(D, "story.md"))
    if not t: return '<p class="empty">No story.md yet. Pick a topic (ideas/decks, tools/deck.py), then write projects/&lt;slug&gt;/story.md.</p>'
    r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "storycheck.py"), slug], capture_output=True, text=True)
    errs = [l.replace("ERROR:", "").strip() for l in (r.stdout + r.stderr).splitlines() if "ERROR" in l]
    def has(*k): return not any(any(x in e.lower() for x in k) for e in errs)
    def chk(label, val, rule, ok): return f'<div class="chk {"ok" if ok else "bad"}"><span>{"Pass" if ok else "Fail"}</span><b>{label}</b><em>{val}</em><small>{rule}</small></div>'
    plants = len(re.findall(r"^PLANT:", t, re.M)); pays = len(re.findall(r"^PAYOFF:", t, re.M))
    vt = re.search(r"(Clarity \d+/10[^.\n]*)", t)
    checks = (chk("Target on screen", "shown" if has("target") else "missing", "a thing, in the first 3 s", has("target")) +
              chk("Analogy", "mapped" if has("analogy") else "too thin", "5+ rows, trope beat = product beat", has("analogy")) +
              chk("Plants and payoffs", f"{plants} / {pays}", "every plant pays off, physically", has("plant", "payoff") and plants >= 2) +
              chk("Fresh viewer", vt.group(1) if vt else ("pass" if has("viewer") else "not run"), "a stranger gets it from pictures and lines", has("viewer")) +
              chk("Story gate", "passes" if not r.returncode else f"{len(errs)} problem(s)", "tools/storycheck.py", not r.returncode))
    head = re.search(r"^#\s+(.*)", t, re.M)
    pitch = section(t, "Pitch") or section(t, "1. Proposition") or section(t, "Proposition")
    beats = section(t, "7. Beat sheet") or section(t, "Beat sheet")
    data = section(t, "Real data")
    return f'''<div class="lead"><h3>{esc(head.group(1) if head else slug)}</h3>{md(pitch)}</div>
<h4 class="sub">Does the story pass?</h4><div class="chks">{checks}</div>{('<ul class="errs">' + "".join(f"<li>{esc(e)}</li>" for e in errs) + '</ul>') if errs else ''}
{('<h4 class="sub">The 40 seconds</h4>' + mdview(beats)) if beats else ''}
{('<h4 class="sub">The real data on screen</h4>' + mdview(data)) if data else ''}
<details class="full" open><summary>Read the full story</summary>{mdview(t)}</details>
{payload(t, "Raw story.md for the AI workflow (not for reading)")}'''

def assets_body():
    """Only what the takes SEND (takes.json refs per group + each group's vref), not every png under assets/ (owner, 2026-12-07)."""
    allf = files("assets/**/*.png", "assets/**/*.jpg")
    tj = os.path.join(D, "takes.json")
    if not os.path.exists(tj): return grid(["assets/**/*.png", "assets/**/*.jpg"], "No assets yet. They are generated only after you approve the moodboard.")
    groups = json.load(open(tj)).get("groups", {}); used = {}
    for g, gc in groups.items():
        for tag, f, desc in gc.get("refs", []): used.setdefault(os.path.normpath(os.path.join(D, "assets", f)), []).append((g, tag, desc))
    cards = []
    for f, us in sorted(used.items(), key=lambda kv: (kv[1][0][0], kv[1][0][1])):
        cap = f'{esc(os.path.relpath(f, D))}<br><b>sent to take {esc(", ".join(sorted({g for g, _, _ in us})))}</b> as {esc(", ".join(sorted({t for _, t, _ in us})))}'
        cards.append(f'<figure><img loading="lazy" src="{rel(f)}" onclick="lb(this.src)"><figcaption>{cap}</figcaption></figure>' if os.path.exists(f)
                     else f'<figure><p class="empty">MISSING {esc(os.path.relpath(f, D))}</p><figcaption>take {esc(", ".join(sorted({g for g, _, _ in us})))}</figcaption></figure>')
    vids = "".join(f'<figure><video controls preload="none" src="{rel(v)}"></video><figcaption>edit/{esc(os.path.basename(v))}: 3D camera reference, take {esc(g)}</figcaption></figure>'
                   for g in groups for v in files(f"edit/vref_{g}.mp4"))
    rest = [f for f in allf if f not in used and "/blockout/" not in rel(f)]
    out = f'<h4 class="sub">Sent to the model ({len(used)} images)</h4><div class="grid">{"".join(cards)}</div>'
    if vids: out += f'<h4 class="sub">3D camera references (video, one per take)</h4><div class="grid vids">{vids}</div>'
    if rest: out += f'<details class="full"><summary>Not sent: {len(rest)} other files (drafts, old versions, sheets)</summary>' + grid([os.path.relpath(f, D) for f in rest], "") + "</details>"
    return out


def threed_body():
    """The 3D step (rv-blockout): numeric camera check, the live animatic to PREVIEW and COMMENT on, the baked renders (2026-12-08)."""
    import urllib.request
    def chk(label, val, rule, ok): return f'<div class="chk {"ok" if ok else "bad"}"><span>{"Pass" if ok else "Fail"}</span><b>{label}</b><em>{val}</em><small>{rule}</small></div>'
    port = 3016
    tail = hconf.PUBLIC_HOST or "127.0.0.1"
    bo = os.path.join(D, "assets", "blockout"); an = os.path.join(bo, "animatic.json"); live = os.path.join(D, "edit", "hf_animatic", "index.html")
    if not os.path.exists(an):
        return ('<p class="empty">Not built yet. After you approve the moodboard I write the blockout from the shot list: set boxes, one camera per shot built from its move words, '
                'then the numeric camera check, then the live 3D animatic you watch here and comment on. Free, no credits.</p>')
    r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "blockcheck.py"), slug], capture_output=True, text=True)
    fails = [l for l in r.stdout.splitlines() if "FAIL" in l]
    up = False
    try: up = urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=1).status == 200
    except Exception: pass
    url = f"{'https' if hconf.PUBLIC_HOST else 'http'}://{tail}:{port}/#project/hf_animatic"
    chks = (chk("Camera check", "passes" if not r.returncode else f"{len(fails)} fail(s)", "what every shot camera really sees (blockcheck.py)", not r.returncode) +
            chk("Live animatic", "built" if os.path.exists(live) else "missing", "edit/hf_animatic (three.js on the Studio clock)", os.path.exists(live)) +
            chk("Preview server", f"up on :{port}" if up else "not running", "tools/studio.py --dir hf_animatic", up))
    howto = (f'<p class="lead"><b>Preview:</b> <a href="{url}" target="_blank">open the 3D animatic</a>. Every shot is a clip on the timeline, with its camera, the people as stand-ins and the set as boxes. '
             f'<b>Comment:</b> click a shot, a person or a prop tag in that window and type; the comment lands in the inbox (tools/inbox.py), your agent fixes <code>assets/blockout/animatic.json</code> and rebuild in about a second, '
             f'then you look again. Approve here only when every camera shows what the script says.</p>')
    emb = f'<iframe src="{url}" style="width:100%;height:760px;border:1px solid var(--k-hairline,#e3e3dd);border-radius:14px;background:#000" loading="lazy"></iframe>' if up else (
        f'<p class="empty">The preview server is not running. I start it with <code>python3 -I tools/animatic_hf.py {esc(slug)}</code> then <code>python3 -I tools/studio.py {esc(slug)} --dir hf_animatic --port {port}</code>.</p>')
    cam = [f for f in files("assets/blockout/camera-audit.md", "assets/blockout/AUDIT.md")]
    extra = "".join(f'<li><a href="{rel(f)}" target="_blank">{esc(os.path.basename(f))}</a></li>' for f in cam)
    return (f'<div class="chks">{chks}</div>' + (('<ul class="errs">' + "".join(f"<li>{esc(l.strip())}</li>" for l in fails[:12]) + '</ul>') if fails else '') + howto + emb +
            ('<h4 class="sub">Baked renders (Blender, free)</h4>' + grid(["assets/blockout/*.png", "assets/blockout/renders/*.png"], "No baked renders yet.")) +
            (f'<h4 class="sub">Audit notes</h4><ul>{extra}</ul>' if extra else ''))

BODIES = {"3d": threed_body, "topic": topic_body, "script": script_body, "prompts": prompts_body,
          "moodboard": lambda: '<h4 class="sub">Storyboard (B&W sheets, one panel per prompt shot)</h4>' + grid(["storyboard/*.png", "storyboard/*.jpg"], "No storyboard sheets yet. They are drawn only after you approve the prompts.") + (lambda m: ('<h4 class="sub">Storyboard map</h4>' + mdview(m)) if m else '')(section(rd(os.path.join(D, "prompts", "storyboard.md")), "Panel map")) + '<h4 class="sub">Moodboard (the look)</h4>' + grid(["moodboard/*.png", "moodboard/*.jpg"], "No moodboard yet. It is generated only after you approve the prompts."),
          "assets": assets_body,
          "takes": takes_body, "edit": edit_body}

def stage_info():
    g = json.load(open(os.path.join(D, "gates.json"))) if os.path.exists(os.path.join(D, "gates.json")) else {}
    if os.path.exists(os.path.join(D, "gates.json")) and "topic" not in g: g["topic"] = {"state": "approved"}  # legacy project
    if "3d" not in g and (any(g.get(s, {}).get("state") == "approved" for s in ("assets", "takes", "edit")) or os.path.exists(os.path.join(D, ".no3d"))): g["3d"] = {"state": "approved"}  # same rule as gate.py
    out = []
    for n, (s, title, take) in enumerate(STAGES):
        st = g.get(s, {}).get("state", "pending"); can, why = True, ""
        prev = [x for x, _, _ in STAGES[:n] if g.get(x, {}).get("state") != "approved"]
        if prev: can, why = False, f"Approve “{prev[0]}” first."
        elif s == "topic":
            if not os.path.exists(os.path.join(D, "story.md")): can, why = False, "Nothing to approve yet: no story.md."
            elif subprocess.run([sys.executable, "-I", os.path.join(HERE, "storycheck.py"), slug], capture_output=True).returncode: can, why = False, "The story gate fails. Fix story.md first."
        elif s != "script" and subprocess.run([sys.executable, "-I", os.path.join(HERE, "gate.py"), "has", slug, s]).returncode:
            can, why = False, "Nothing to approve yet: this stage has no files."
        elif s == "script":
            r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "shotcheck.py"), slug], capture_output=True, text=True)
            if r.returncode: can, why = False, "The cut breaks a rule. Fix the shot list first."
            elif subprocess.run([sys.executable, "-I", os.path.join(HERE, "dialcheck.py"), slug], capture_output=True).returncode: can, why = False, "The dialogue breaks a rule (dialcheck). Fix the talk first."
        out.append(dict(id=s, sig=len(files(*{'prompts':['prompts/*'],'moodboard':['moodboard/*','storyboard/*'],'3d':['assets/blockout/animatic.json','edit/hf_animatic/index.html'],'assets':['assets/**/*'],'takes':['takes/*'],'edit':['edl.md','final*.mp4']}.get(s,['story.md'] if s == 'topic' else ['brief.md']))), title=title, take=take, state=st, note=g.get(s, {}).get("note", ""), unlock=UNLOCK[s], can=can, why=why))
    return out

def page():
    info = stage_info()
    first = next((x["id"] for x in info if x["state"] != "approved"), STAGES[-1][0])
    panels = ""
    for n, (s, title, take) in enumerate(STAGES):
        try: b = BODIES[s]()
        except Exception as ex: b = f'<p class="empty">Could not render this stage: {esc(str(ex))}</p>'
        panels += f'''<section class="panel" id="p-{s}" hidden><div class="k-eyebrow k-type-eyebrow"><span class="k-eyebrow-dot"></span>Step {n+1} of {len(STAGES)}</div>
<h2>{title}</h2><p class="take"><b>Take.</b> {take}</p>{b}</section>'''
    return f'''<!doctype html><html><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Review · {esc(slug)}</title>
<link rel="stylesheet" href="/kit/core.css"><link rel="stylesheet" href="/kit/c/Button.css"><link rel="stylesheet" href="/kit/c/Pill.css"><link rel="stylesheet" href="/kit/c/Eyebrow.css"><link rel="stylesheet" href="/kit/flat.css" data-kit-pack>
<style>
body{{margin:0;background:var(--k-ground,#f6f6f3);color:var(--k-ink);font-family:var(--k-font-sans,Inter,system-ui,sans-serif);line-height:1.6;font-size:17px;padding-bottom:150px}}
header.top{{position:sticky;top:0;z-index:5;background:color-mix(in srgb,var(--k-ground,#f6f6f3) 92%,transparent);backdrop-filter:blur(8px);border-bottom:1px solid var(--k-hairline,#e3e3dd);padding:14px 32px}}
.top h1{{margin:0 0 10px;font-size:15px;font-weight:600}}.top h1 span{{color:var(--k-mute,#6b6f6c);font-weight:400}}.top h1 em{{float:right;font-style:normal;color:var(--k-mute,#6b6f6c);font-size:13px}}
.steps{{display:flex;gap:6px;flex-wrap:wrap}}.step{{display:flex;align-items:center;gap:8px;cursor:pointer;font:inherit;color:var(--k-ink);border:1px solid var(--k-hairline,#e3e3dd);border-radius:999px;padding:5px 12px 5px 6px;font-size:13px;background:#fff}}
.step i{{display:grid;place-items:center;width:20px;height:20px;border-radius:50%;background:var(--k-hairline,#e3e3dd);font:600 11px/1 inherit;font-style:normal}}.step em{{font-style:normal;color:var(--k-mute,#6b6f6c);font-size:11px;text-transform:uppercase;letter-spacing:.06em}}
.step.here{{box-shadow:0 0 0 2px var(--k-accent)}}.step.approved i{{background:var(--k-positive,#1c8a5a);color:#fff}}.step.approved em{{color:var(--k-positive,#1c8a5a)}}.step.changes i{{background:var(--k-negative,#c4452f);color:#fff}}.step.changes em{{color:var(--k-negative,#c4452f)}}
main{{max-width:1080px;margin:0 auto;padding:0 32px}}.panel{{padding:56px 0 24px}}
h2{{font-size:40px;line-height:1.1;letter-spacing:-.02em;font-weight:500;margin:14px 0 10px}}.take{{font-size:20px;max-width:640px;margin:0 0 28px;border-left:3px solid var(--k-accent);padding-left:14px}}.take b{{color:var(--k-accent)}}
h3{{font-size:26px;letter-spacing:-.015em;font-weight:500;margin:0 0 8px}}h4.sub{{font-size:12px;text-transform:uppercase;letter-spacing:.1em;color:var(--k-mute,#6b6f6c);margin:44px 0 14px;font-weight:600}}
.lead{{max-width:700px}}.lead p,.prose p{{max-width:700px}}.mute,.empty{{color:var(--k-mute,#6b6f6c)}}code{{background:#ecece6;border-radius:5px;padding:1px 6px;font-size:.88em}}
.chks{{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:10px}}.chk{{background:#fff;border:1px solid var(--k-hairline,#e3e3dd);border-radius:14px;padding:14px 16px;display:grid;gap:2px}}
.chk span{{font:600 11px/1 inherit;text-transform:uppercase;letter-spacing:.08em}}.chk.ok span{{color:var(--k-positive,#1c8a5a)}}.chk.bad span,.chk.bad{{color:var(--k-negative,#c4452f)}}.chk b{{font-weight:500;color:var(--k-ink)}}.chk em{{font-style:normal;font-size:22px;letter-spacing:-.01em;color:var(--k-ink)}}.chk small{{color:var(--k-mute,#6b6f6c);font-size:12px}}.errs{{color:var(--k-negative,#c4452f)}}
.timeline{{display:flex;gap:2px;height:48px;border-radius:12px;overflow:hidden}}.seg{{display:block;border:0;padding:0;cursor:pointer;opacity:.9;transition:opacity .15s,transform .15s}}.seg:hover,.seg.hl{{opacity:1;transform:scaleY(1.12)}}.ticks{{display:flex;justify-content:space-between;font-size:11px;color:var(--k-mute,#6b6f6c);margin-top:6px}}
.gA{{background:var(--k-accent)}}.gB{{background:#6c7bd6}}.gC{{background:#c9863a}}.gT{{background:#3a9c8a}}.gD{{background:#b5577a}}.gE{{background:#7a8f3a}}.gI{{background:var(--k-ink)}}.legend{{display:flex;gap:18px;margin-top:12px;font-size:13px;flex-wrap:wrap}}.lg i{{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:6px}}
.filters{{display:flex;gap:8px;margin-bottom:14px;flex-wrap:wrap}}.f{{border:1px solid var(--k-hairline,#e3e3dd);background:#fff;border-radius:999px;padding:5px 14px;font:inherit;font-size:13px;cursor:pointer}}.f.on{{background:var(--k-ink);color:#fff}}
.shots{{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:12px}}.shot{{background:#fff;border:1px solid var(--k-hairline,#e3e3dd);border-top:4px solid;border-radius:14px;padding:14px 16px;transition:box-shadow .15s}}.shot.hl{{box-shadow:0 0 0 2px var(--k-accent)}}
.shot.gA{{border-top-color:var(--k-accent)}}.shot.gB{{border-top-color:#6c7bd6}}.talk{{display:flex;flex-direction:column;gap:6px;margin:10px 0 18px}}.talkchk{{grid-template-columns:1fr!important}}.talkchk em{{font-size:14px!important;font-style:normal}}.talkmeta{{max-width:760px}}.vals{{margin:4px 0 10px 18px;font-size:14px}}.talkmeta .meta{{font-size:14px;color:var(--k-ink)}}.tl{{display:grid;grid-template-columns:max-content max-content 1fr;gap:4px 10px;align-items:baseline;padding:8px 12px;border-left:3px solid var(--k-line,#ddd)}}.tl p{{grid-column:1/-1;margin:2px 0 0;font-size:17px}}.tl i{{color:var(--k-mute,#888);font-size:13px}}@media(max-width:760px){{.tl{{grid-template-columns:max-content 1fr}}.tl i{{grid-column:1/-1}}}}.tl.beat{{display:block;border-left-color:transparent;padding:2px 12px}}.shot.gC{{border-top-color:#c9863a}}.shot.gT{{border-top-color:#3a9c8a}}.shot.gD{{border-top-color:#b5577a}}.shot.gE{{border-top-color:#7a8f3a}}.shot.gI{{border-top-color:var(--k-ink)}}
.shot header{{display:flex;align-items:center;gap:10px;font-size:12px;color:var(--k-mute,#6b6f6c)}}.shot header b{{font-size:20px;color:var(--k-ink);letter-spacing:-.02em}}.shot header em{{margin-left:auto;font-style:normal;color:#fff;border-radius:999px;padding:1px 9px;font-size:11px}}
.pic{{margin:10px 0;font-size:15px}}.meta{{margin:2px 0;font-size:13px;color:#555}}.meta b{{display:inline-block;min-width:62px;color:#222;font-weight:600}}blockquote{{margin:0;padding:8px 12px;background:#f1f1ec;border-radius:10px;font-size:15px;font-style:italic}}
.vt{{display:inline-block;font-style:normal;color:#fff;border-radius:999px;padding:0 8px;font-size:11px;font-weight:600;letter-spacing:.02em;vertical-align:1px}}blockquote .vt{{margin-bottom:4px}}.spoken{{list-style:none;padding:0;max-width:700px}}.spoken li{{display:flex;gap:16px;padding:10px 0;border-bottom:1px solid var(--k-hairline,#e3e3dd);font-size:19px}}.spoken li span{{flex:0 0 52px;font-size:12px;color:var(--k-mute,#6b6f6c);padding-top:6px;font-variant-numeric:tabular-nums}}
.tbl{{overflow-x:auto;border:1px solid var(--k-hairline,#e3e3dd);border-radius:14px;background:#fff}}table{{border-collapse:collapse;width:100%;font-size:14px}}th{{text-align:left;font-size:11px;text-transform:uppercase;letter-spacing:.08em;color:var(--k-mute,#6b6f6c);padding:12px 14px;border-bottom:1px solid var(--k-hairline,#e3e3dd)}}td{{padding:11px 14px;border-bottom:1px solid #f0f0ea;vertical-align:top}}tr:last-child td{{border-bottom:0}}
details.full>summary{{cursor:pointer;font-weight:600;margin:40px 0 10px}}.md{{max-width:760px}}.md h1{{font-size:30px;letter-spacing:-.02em;font-weight:500;margin:28px 0 8px}}.md h2{{font-size:22px;letter-spacing:-.01em;margin:36px 0 8px}}.md h3{{font-size:17px;margin:24px 0 6px}}.md td:nth-child(2),.md td:first-child{{white-space:nowrap}}.md table{{display:block;overflow-x:auto;background:#fff;border:1px solid var(--k-hairline,#e3e3dd);border-radius:14px;margin:14px 0;font-size:14px}}.md blockquote{{font-style:normal;background:#f1f1ec}}.md li{{margin:4px 0}}.md hr{{border:0;border-top:1px solid var(--k-hairline,#e3e3dd);margin:28px 0}}.md pre{{font-size:12.5px}}.md code{{white-space:pre-wrap}}
details.raw{{margin-top:36px;position:relative}}details.raw summary{{cursor:pointer;color:var(--k-mute,#6b6f6c);font-size:13px}}pre{{background:#14201c;color:#d8e8e0;padding:16px;border-radius:12px;overflow:auto;white-space:pre-wrap;font:12.5px/1.55 ui-monospace,monospace}}.copy{{position:absolute;right:8px;top:30px;z-index:1;font:inherit;font-size:12px;border:0;border-radius:8px;padding:4px 10px;cursor:pointer}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:14px}}.grid.vids{{grid-template-columns:repeat(auto-fill,minmax(300px,1fr))}}figure{{margin:0}}figure img,figure video{{width:100%;border-radius:14px;display:block;cursor:zoom-in;border:1px solid var(--k-hairline,#e3e3dd)}}figcaption{{font-size:12px;color:var(--k-mute,#6b6f6c);margin-top:6px}}video.final{{max-height:60vh;border-radius:14px}}
/* decision bar */
#dec{{position:fixed;left:0;right:0;bottom:0;z-index:8;background:#fff;border-top:1px solid var(--k-hairline,#e3e3dd);box-shadow:0 -10px 30px rgba(20,30,25,.06);padding:14px 32px}}
#dec .row{{max-width:1080px;margin:0 auto;display:flex;gap:16px;align-items:center}}#dec .who{{flex:1;min-width:0}}#dec .who b{{display:block;font-size:16px}}#dec .who small{{color:var(--k-mute,#6b6f6c);font-size:13px;display:block}}
#dec .nv{{border:1px solid var(--k-hairline,#e3e3dd);background:#fff;border-radius:10px;width:40px;height:40px;font-size:18px;cursor:pointer}}#dec .nv:disabled{{opacity:.35;cursor:default}}
#dec .ok{{background:var(--k-accent);color:#fff;border:0;border-radius:12px;padding:12px 20px;font:600 15px inherit;cursor:pointer}}#dec .ok:disabled{{background:#d9dcd8;color:#7a817d;cursor:not-allowed}}#dec .ok.done{{background:#e4f3ea;color:#1c6b47}}
#dec .chg{{border:1px solid var(--k-hairline,#e3e3dd);background:#fff;border-radius:12px;padding:12px 16px;font:inherit;font-size:15px;cursor:pointer}}
#dec .note{{max-width:1080px;margin:10px auto 0;display:none;gap:10px}}#dec .note.open{{display:flex}}#dec textarea{{flex:1;min-height:56px;border:1px solid var(--k-hairline,#e3e3dd);border-radius:12px;padding:10px 12px;font:inherit;font-size:14px;background:#faf9f6}}
#toast{{position:fixed;left:50%;bottom:120px;transform:translateX(-50%) translateY(20px);background:#14201c;color:#fff;padding:10px 18px;border-radius:12px;opacity:0;pointer-events:none;transition:.25s;z-index:30;font-size:14px}}#toast.on{{opacity:1;transform:translateX(-50%)}}
#lb{{display:none;position:fixed;inset:0;background:rgba(10,14,12,.88);z-index:20;place-items:center;cursor:zoom-out}}#lb img{{max-width:94vw;max-height:94vh;border-radius:12px}}
@media(max-width:760px){{
body{{font-size:16px;line-height:1.55}}
header.top{{padding:10px 0 8px;padding-top:max(10px,env(safe-area-inset-top))}}.top h1{{font-size:14px;margin:0 16px 8px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}.top h1 em{{font-size:12px}}
.steps{{flex-wrap:nowrap;overflow-x:auto;scroll-snap-type:x proximity;padding:2px 16px 4px;scrollbar-width:none;-webkit-overflow-scrolling:touch}}.steps::-webkit-scrollbar{{display:none}}
.step{{flex:0 0 auto;scroll-snap-align:center;padding:6px 12px 6px 6px;min-height:36px}}.step em{{display:none}}.step.here em{{display:inline}}
main{{padding:0 16px}}.panel{{padding:24px 0 16px}}
h2{{font-size:26px;margin:10px 0 8px}}.take{{font-size:17px;margin:0 0 20px;padding-left:12px}}h3{{font-size:21px}}h4.sub{{margin:32px 0 10px}}
.chks{{grid-template-columns:1fr 1fr;gap:8px}}.chk{{padding:12px}}.chk em{{font-size:19px}}
.timeline{{height:36px;border-radius:10px}}.legend{{gap:10px 14px}}
.filters{{flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none;margin:0 -16px 12px;padding:0 16px}}.filters::-webkit-scrollbar{{display:none}}.f{{flex:0 0 auto;min-height:34px}}
.shots,.grid,.grid.vids{{grid-template-columns:1fr}}.shot{{padding:12px 14px}}
.spoken li{{font-size:16px;gap:12px}}.spoken li span{{flex-basis:44px}}
table,.md table{{font-size:13px}}th{{padding:10px}}td{{padding:9px 10px}}.md td:nth-child(2),.md td:first-child{{white-space:normal}}
.md h1{{font-size:24px}}.md h2{{font-size:19px}}pre,.md pre{{font-size:11.5px;padding:12px}}
video.final{{max-height:70vh;width:100%;object-fit:contain;background:#000}}
#dec{{padding:10px 12px;padding-bottom:max(10px,env(safe-area-inset-bottom))}}
#dec .row{{display:grid;grid-template-columns:40px 1fr 1fr 40px;grid-template-areas:"p w w n" "c c o o";gap:8px 10px}}
#dec #prev{{grid-area:p}}#dec #next{{grid-area:n}}#dec .who{{grid-area:w;text-align:center}}#dec .who b{{font-size:14px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
#dec .who small{{font-size:12px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;line-height:1.35}}
#dec .chg{{grid-area:c;padding:12px 10px;font-size:14px}}#dec .ok{{grid-area:o;padding:12px 14px;font-size:15px}}
#dec .note.open{{flex-direction:column}}#dec textarea{{font-size:16px;min-height:64px}}#dec:has(.note.open) .who small{{display:none}}#dec #send{{width:100%}}
#toast{{bottom:auto;top:12px;max-width:90vw;text-align:center}}
}}
</style></head><body>
<div class="k-grounded" data-brand="brand" data-style="flat" data-ground="light" data-motion="calm" data-register="plain">
<header class="top"><h1>Review <span>· {esc(slug)}</span><em id="count"></em></h1><nav class="steps" id="steps"></nav></header>
<main>{panels}</main>
<div id="dec"><div class="row"><button class="nv" id="prev" title="Previous stage (←)">←</button>
<div class="who"><b id="d-title"></b><small id="d-sub"></small></div>
<button class="chg" id="chg">Request changes</button><button class="ok" id="ok"></button><button class="nv" id="next" title="Next stage (→)">→</button></div>
<div class="note" id="note"><textarea id="note-t" placeholder="What should change? The chat reads this."></textarea><button class="ok" id="send">Send note</button></div></div></div>
<div id="toast"></div><div id="lb" onclick="this.style.display='none'"><img></div>
<script src="/kit/marked.umd.js"></script><script>
let S={json.dumps(info)}, cur={json.dumps(first)}; const ids=S.map(s=>s.id), $=q=>document.querySelector(q);
document.querySelectorAll('.md').forEach(e=>{{e.innerHTML=marked.parse(e.dataset.md,{{gfm:true,breaks:false}})}});
function toast(t){{const e=$('#toast');e.textContent=t;e.classList.add('on');clearTimeout(toast.t);toast.t=setTimeout(()=>e.classList.remove('on'),2600)}}
function show(id,push){{cur=id;document.querySelectorAll('.panel').forEach(p=>p.hidden=p.id!=='p-'+id);if(push!==false)scrollTo({{top:0}});location.hash='/'+id;draw()}}
function draw(){{const i=ids.indexOf(cur),s=S[i];
 $('#steps').innerHTML=S.map((x,n)=>`<button class="step ${{x.state}} ${{x.id==cur?'here':''}}" onclick="show('${{x.id}}')"><i>${{x.state=='approved'?'✓':n+1}}</i>${{x.title.split(' and ')[0]}}<em>${{x.state}}</em></button>`).join('');
 $('#count').textContent=S.filter(x=>x.state=='approved').length+' of '+S.length+' approved';
 $('#d-title').textContent=s.title+' · '+({{approved:'approved',changes:'changes requested',pending:'waiting for you'}})[s.state];
 $('#d-sub').textContent=s.why||(s.state=='approved'?'Approved. You can reopen it.':s.state=='changes'?'Your note: '+s.note:s.unlock);
 const ok=$('#ok');ok.className='ok'+(s.state=='approved'?' done':'');ok.disabled=!s.can&&s.state!='approved';
 ok.textContent=s.state=='approved'?'Approved ✓ · Reopen':(i<S.length-1?'Approve and continue →':'Approve');
 $('#prev').disabled=i==0;$('#next').disabled=i==S.length-1;$('#note-t').value=s.state=='changes'?s.note:'';$('#note').classList.remove('open');fit();const h=document.querySelector('.step.here');h&&h.scrollIntoView({{block:'nearest',inline:'center'}})}}
function fit(){{document.body.style.paddingBottom=($('#dec').offsetHeight+32)+'px'}}addEventListener('resize',fit);addEventListener('hashchange',()=>{{const h=(location.hash.match(/#\\/(\\w+)/)||[])[1];if(h&&h!==cur&&ids.includes(h))show(h)}});
async function act(a,note){{const r=await fetch('/act',{{method:'POST',body:JSON.stringify({{stage:cur,action:a,note:note||''}})}});const j=await r.json();
 if(!j.ok){{toast(j.msg||'Could not save');return false}}act.last=j;S=await (await fetch('/state')).json();return true}}
$('#ok').onclick=async()=>{{const s=S.find(x=>x.id==cur);
 if(s.state=='approved'){{if(await act('reject','Reopened by the owner')){{toast(s.title+' reopened. Later stages reset.');draw()}}return}}
 if(await act('approve')){{const i=ids.indexOf(cur);toast(s.title+' approved. '+(act.last.delivered?'Claude is on it.':'Saved, but Claude was not reached.'));i<S.length-1?show(ids[i+1]):draw()}}}};
$('#chg').onclick=()=>{{$('#note').classList.toggle('open');fit();$('#note-t').focus()}};
$('#send').onclick=async()=>{{const n=$('#note-t').value.trim();if(!n){{toast('Write what should change first.');return}}if(await act('reject',n)){{toast(act.last.delivered?'Sent to Claude.':'Saved, but Claude was not reached.');draw()}}}};
$('#prev').onclick=()=>show(ids[ids.indexOf(cur)-1]);$('#next').onclick=()=>show(ids[ids.indexOf(cur)+1]);
addEventListener('keydown',e=>{{if(/TEXTAREA|INPUT/.test(e.target.tagName))return;if(e.key=='ArrowLeft'&&ids.indexOf(cur)>0)$('#prev').click();if(e.key=='ArrowRight'&&ids.indexOf(cur)<S.length-1)$('#next').click()}});
function lb(s){{const l=$('#lb');l.querySelector('img').src=s;l.style.display='grid'}}
function cp(b){{navigator.clipboard.writeText(b.nextElementSibling.textContent);b.textContent='Copied';setTimeout(()=>b.textContent='Copy',1200)}}
function flt(g,b){{document.querySelectorAll('.f').forEach(x=>x.classList.remove('on'));b.classList.add('on');document.querySelectorAll('.shot').forEach(s=>s.style.display=(!g||s.dataset.g==g)?'':'none')}}
document.addEventListener('click',e=>{{const sg=e.target.closest('.seg');if(sg){{const c=document.getElementById('shot-'+sg.dataset.n);c.scrollIntoView({{behavior:'smooth',block:'center'}});c.classList.add('hl');setTimeout(()=>c.classList.remove('hl'),1600)}}}});
document.addEventListener('mouseover',e=>{{const c=e.target.closest('.shot');document.querySelectorAll('.seg.hl').forEach(x=>x.classList.remove('hl'));if(c){{const s=document.querySelector('.seg[data-n="'+c.id.slice(5)+'"]');s&&s.classList.add('hl')}}}});
async function poll(){{try{{const n=await (await fetch('/state')).json();const ch=n.filter(x=>{{const o=S.find(y=>y.id==x.id);return o&&(o.sig!=x.sig||o.state!=x.state)}});S=n;
 for(const x of ch){{const h=await (await fetch('/panel/'+x.id)).text();const p=document.querySelector('#p-'+x.id);const head=p.querySelector('.take');while(head.nextSibling)head.nextSibling.remove();head.insertAdjacentHTML('afterend',h);p.querySelectorAll('.md').forEach(e=>{{e.innerHTML=marked.parse(e.dataset.md,{{gfm:true}})}});if(x.id!=cur)toast('New in '+x.title+'.')}}
 if(ch.length)draw()}}catch(e){{}}}}
setInterval(poll,4000);
const h=(location.hash.match(/#\\/(\\w+)/)||[])[1];show(ids.includes(h)?h:cur,false);
</script></body></html>'''

def notify(stage, action, note, ok):
    """Tell the agent about the decision: POST to the comment inbox (tools/inbox.py), which writes inbox/INBOX.md (+ runs claude if comments.mode = claude)."""
    import urllib.request
    cf = os.path.join(D, "session.json"); c = json.load(open(cf)) if os.path.exists(cf) else {}
    cap = c.get("spend_cap_credits", 0); who = hconf.OWNER
    if action == "approve":
        nxt = NEXT[stage].format(slug=slug, cap=cap)
        text = f"[Review] {who} APPROVED stage '{stage}' of {slug} on the review page. Next: {nxt}"
    else:
        text = f"[Review] {who} asked for CHANGES on stage '{stage}' of {slug}: {note}. Revise only that stage, re-run its checks (shotcheck/preflight), then stop for review. Later stages were reset."
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{hconf.INBOX_PORT}/api/agent/send", data=json.dumps({"cwd": str(hconf.ROOT), "message": text}).encode(), headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=8).read(); return True, "sent to the inbox (inbox/INBOX.md)"
    except Exception as e: return False, f"inbox not running ({e}): start it with python3 -I tools/inbox.py serve; the decision is saved in gates.json"

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, code, data, ct="text/html; charset=utf-8"):
        self.send_response(code); self.send_header("Content-Type", ct); self.send_header("Content-Length", str(len(data))); self.send_header("Cache-Control", "no-cache"); self.end_headers(); self.wfile.write(data)
    def serve_file(self, root, sub):
        f = os.path.realpath(os.path.join(root, sub.split("?")[0]))
        if not f.startswith(os.path.realpath(root)) or not os.path.isfile(f): return self.send(404, b"no")
        self.send(200, open(f, "rb").read(), mimetypes.guess_type(f)[0] or "application/octet-stream")
    def do_GET(self):
        if self.path.startswith("/f/"): return self.serve_file(D, self.path[3:])
        if self.path.startswith("/kit/"): return self.serve_file(ASSETS, self.path[5:])
        if self.path.startswith("/panel/"):
            st = self.path[7:].split("?")[0]
            return self.send(200, BODIES[st]().encode()) if st in BODIES else self.send(404, b"no")
        if self.path.startswith("/state"): return self.send(200, json.dumps(stage_info()).encode(), "application/json")
        self.send(200, page().encode())
    def do_POST(self):
        j = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        s, a, n = j["stage"], j["action"], j.get("note", "")
        if s not in [x[0] for x in STAGES]: return self.send(400, b"{}", "application/json")
        r = gate("approve" if a == "approve" else "reject", slug, s, "--note", n)
        os.makedirs(os.path.join(D, "reviews"), exist_ok=True)
        open(os.path.join(D, "reviews", "comments.jsonl"), "a").write(json.dumps({"ts": datetime.datetime.now().isoformat(timespec="seconds"), "stage": s, "action": a, "note": n, "ok": r.returncode == 0}) + "\n")
        dl, dm = notify(s, a, n, r.returncode == 0) if r.returncode == 0 else (False, "")
        self.send(200, json.dumps({"ok": r.returncode == 0, "msg": (r.stdout + r.stderr).strip(), "delivered": dl, "note": dm}).encode(), "application/json")

if sys.argv[1] == "serve":
    print(f"review page for {slug}: http://127.0.0.1:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
