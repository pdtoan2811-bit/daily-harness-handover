#!/usr/bin/env python3
"""hub.py - the Project Hub: manage every project, its stages, approvals, requests, spend and comments in one browser page. (!help)
Local, free, stdlib only. No calendar, no bookings: this is the production side only.

  python3 -I tools/hub.py serve [--port 8780]        http://127.0.0.1:8780   (starts the comment inbox too)

What it shows, per project (projects/<slug>/): the 8 stages (topic -> script -> prompts -> moodboard -> 3d -> assets -> takes -> edit) from
gates.json, what the agent is doing now (steps.json), requests waiting for you (requests.json: spend / publish asks), credits (ledger.csv),
your comments (reviews/comments.jsonl). Buttons: Approve / Request changes (run tools/gate.py, which enforces every check), run checks,
open the full stage review page (tools/review.py), open the comment-mode Studio (tools/studio.py), create a project.
Approving, declining and launching need the page's token: the agent's CLI (tools/hubctl.py) can ask, mark steps, read, but never approve.
Open it from other devices only behind your own VPN/login (local/harness.toml [studio] bind / public_host)."""
import os, sys, gzip, hashlib, pathlib, json, csv, glob, subprocess, secrets, time, datetime, re, urllib.request, mimetypes, signal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import urllib.parse
import hconf, gate
BASE = str(hconf.ROOT / "projects"); ASSETS = os.path.join(HERE, "hub-assets")
STAGES = [
 ("topic", "Topic and story", "Is this worth making? The idea, the story, the real data. Nothing is drawn or spent before this is approved.", "story.md"),
 ("script", "Script and shot list", "The talk and the cut, timed. Both gates (shotcheck, dialcheck) must pass.", "brief.md"),
 ("prompts", "Prompts", "What the AI will be told, shot by shot, plus real reference images.", "prompts/*"),
 ("moodboard", "Storyboard and moodboard", "Every shot in order on one board, plus the look.", "moodboard/*  storyboard/*"),
 ("3d", "3D blockout and animatic", "The room and every camera in 3D before any asset or take is bought. Free.", "assets/blockout/animatic.json"),
 ("assets", "Assets", "Character, place and prop stills the takes are built from.", "assets/**"),
 ("takes", "Takes", "The generated clips and what they cost.", "takes/*.mp4"),
 ("edit", "Edit and post", "Cut, voice, music, captions. Approve means ready to post.", "edl.md  final*.mp4  edit/edl.md  edit/final*.mp4"),
]
IDS = [s[0] for s in STAGES]
SHORT = {"topic": "Topic", "script": "Script", "prompts": "Prompts", "moodboard": "Storyboard", "3d": "3D", "assets": "Assets", "takes": "Takes", "edit": "Edit"}
HINT = {
 "topic": "Look for: one clear premise you would watch, who it is for, and where any real facts come from. Say no early; nothing is spent yet.",
 "script": "Look for: a strong first 2 seconds, one idea per line, lines you could say out loud, and numbers that have a source. Run checks must pass.",
 "prompts": "Look for: each shot says who, where, what moves and how the camera behaves. Vague prompts become slop takes.",
 "moodboard": "Look for: shots read in order, one look across all of them, and a cast you can tell apart at a glance.",
 "3d": "Look for: every camera angle and move works in the cheap 3D version. Fix staging here, it is free; after this it costs credits.",
 "assets": "Look for: same face, same place, same props in every still. A mismatch here repeats in every take.",
 "takes": "Look for: acting, continuity and artefacts (hands, text, faces). Check the credits panel before asking for retakes.",
 "edit": "Look for: pace, captions, sound and the ending. Approve means you are ready to post it.",
}
def page():
    """index.html with the shared premium kit CSS inlined and the owner's brand accent applied (local/brand/brand.json)."""
    kit = pathlib.Path(HERE) / "review-assets" / "kit-premium.css"
    css = kit.read_text(encoding="utf-8") if kit.exists() else ""
    acc = str(hconf.brand().get("accent", "")).strip()
    if re.fullmatch(r"#[0-9a-fA-F]{6}", acc):
        lin = lambda v: (v / 12.92) if v <= .04045 else ((v + .055) / 1.055) ** 2.4
        L = sum(w * lin(int(acc[i:i + 2], 16) / 255) for w, i in ((.2126, 1), (.7152, 3), (.0722, 5)))
        on = "#17191e" if L > .3 else "#ffffff"   # readable label on the accent fill (contrast, not taste)
        css += (f"[data-ground]{{--k-accent:{acc};--k-accent-bright:{acc};--k-on-accent:{on};--k-accent-ink:color-mix(in srgb,{acc} 55%,#000)}}"
                f'[data-ground="dark"]{{--k-accent-ink:{acc}}}')
    return open(os.path.join(ASSETS, "index.html"), encoding="utf-8").read().replace("__KIT__", css)
def studio_built():
    try: sf = hconf.STUDIO_FORK; return sf.exists() and (sf.parent.parent / "dist").exists()
    except Exception: return False
TOKEN = secrets.token_urlsafe(16)
STEP_STATES = ("todo", "doing", "waiting", "blocked", "done", "skipped")
GATED = ("credits", "publish")   # an agent may not set these doing/done: it must ask, you click

def pj(slug): return os.path.join(BASE, slug)
def jl(p, d=None):
    try: return json.load(open(p))
    except Exception: return d
def jw(p, o): os.makedirs(os.path.dirname(p), exist_ok=True); json.dump(o, open(p, "w"), indent=1)
def now(): return datetime.datetime.now().isoformat(timespec="seconds")
def slugs(): return sorted([os.path.basename(d) for d in glob.glob(os.path.join(BASE, "*")) if os.path.isdir(d) and not os.path.basename(d).startswith(("_", "."))], reverse=True)
def title(slug):
    for f in ("brief.md", "story.md"):
        try:
            for l in open(os.path.join(pj(slug), f), encoding="utf-8"):
                if l.startswith("#"): return re.sub(r"^#+\s*(Brief\s*[—-]\s*)?", "", l).strip() or slug
        except Exception: pass
    return slug
def gates(slug):
    g = jl(os.path.join(pj(slug), "gates.json"), {}) or {}
    return {s: g.get(s, {"state": "pending"}) for s in IDS}
def has_files(slug, stage): return gate.has(slug, stage)   # in-process: no Python started per stage (was ~30 ms each)
def ledger(slug):
    rows = []
    try: rows = list(csv.DictReader(open(os.path.join(pj(slug), "ledger.csv"))))
    except Exception: pass
    f = lambda x: float(x) if x not in (None, "") else 0.0
    est = sum(f(r.get("est")) for r in rows); act = sum(f(r.get("actual")) for r in rows)
    b = jl(os.path.join(pj(slug), "budget.json"), {}) or {}
    return {"rows": rows[-12:], "n": len(rows), "est": est, "actual": act, "budget": b.get("budget") or b.get("cap") or 0}
def steps(slug): return jl(os.path.join(pj(slug), "steps.json"), []) or []
def requests(slug): return jl(os.path.join(pj(slug), "requests.json"), []) or []
def short_note(msg):
    """Studio comment notes arrive as a long block (header, project path, frame file, follow-up text): keep 'time · "what you wrote"'."""
    notes = re.findall(r'^\s*[\u2460-\u2473]\s*(\d+:\d+(?:\.\d)?)\s*\u00b7[^\u2014\n]*\u2014\s*"?(.*?)"?\s*$', msg or "", re.M)
    if not notes: return (msg or "").strip().split("\n")[0][:160]
    t0, txt = notes[0]; return f"{t0} \u00b7 \u201c{txt[:140]}\u201d" + (f" (+{len(notes) - 1} more)" if len(notes) > 1 else "")
def comments(slug):
    out = []
    try:
        for l in open(os.path.join(pj(slug), "reviews", "comments.jsonl")):
            try:
                r = json.loads(l)
                if r.get("message"): r["short"] = short_note(r["message"]); out.append(r)     # approve/reject rows are the review log (see reviewlog), not comments
            except Exception: pass
    except Exception: pass
    return out[-30:]
_MEMO = {}
def memo(fn, ttl=2.0):
    def w(slug):
        k = (fn.__name__, slug); hit = _MEMO.get(k)
        if hit and time.time() - hit[0] < ttl: return hit[1]
        v = fn(slug); _MEMO[k] = (time.time(), v); return v
    w.__name__ = fn.__name__; return w
STATES = ("active", "held", "archived", "aborted")
SPENDS = ("moodboard", "assets", "takes")   # stages whose work may cost credits: the agent still has to ask, per spend
def hubstate(slug): return {**{"state": "active", "why": "", "at": ""}, **(jl(os.path.join(pj(slug), "hub.json"), {}) or {})}
def log(slug, who, text):
    try:
        with open(os.path.join(pj(slug), "activity.jsonl"), "a", encoding="utf-8") as f: f.write(json.dumps({"at": now(), "who": who, "text": text}) + "\n")
    except Exception: pass
def reviewlog(slug):
    """rows review.py / gate.py wrote to reviews/comments.jsonl ({ts, stage, action, note}): the approval trail of an older project."""
    out = []
    try:
        for l in open(os.path.join(pj(slug), "reviews", "comments.jsonl"), encoding="utf-8"):
            try: r = json.loads(l)
            except Exception: continue
            if r.get("action") and r.get("ts"):
                out.append({"at": str(r["ts"])[:19], "who": "you", "text": {"approve": "Approved ", "reject": "Asked for changes on "}.get(r["action"], r["action"] + " ") + str(r.get("stage", "")) + (f": {r['note']}" if r.get("note") else "")})
    except Exception: pass
    return out
def timeline(slug, n=30):
    ev = []
    try:
        for l in open(os.path.join(pj(slug), "activity.jsonl"), encoding="utf-8"):
            try: ev.append(json.loads(l))
            except Exception: pass
    except Exception: pass
    for x in steps(slug):
        if x.get("at") and x.get("state") in ("doing", "done", "blocked", "waiting"): ev.append({"at": x["at"], "who": "agent", "text": f"{x.get('label') or x['key']}: {x['state']}"})
    for r in requests(slug):
        if r.get("at"): ev.append({"at": r["at"], "who": "agent", "text": f"Asked: {r['what']}" + (f" ({r['cost']})" if r.get("cost") else "")})
    g = gates(slug)
    for st_, v in g.items():
        if v.get("state") in ("approved", "changes") and v.get("at"):
            ev.append({"at": str(v["at"])[:19], "who": "you", "text": ("Approved " if v["state"] == "approved" else "Asked for changes on ") + st_ + (f": {v['note']}" if v.get("note") else "")})
    ev += reviewlog(slug)
    uniq = {}
    for e in sorted(ev, key=lambda e: len(e["text"]), reverse=True):   # same minute + same "Approved <stage>" = one event; keep the one with the note
        uniq.setdefault((e.get("at", "")[:16], e["text"].split(":")[0]), e)
    ev = list(uniq.values())
    for c in comments(slug):
        t = c.get("at") or c.get("ts") or c.get("time") or ""
        if t and c.get("message"): ev.append({"at": str(t)[:19], "who": "you", "text": "Comment: " + short_note(c.get("message"))})
    return sorted(ev, key=lambda e: e.get("at", ""), reverse=True)[:n]
def _summary(slug):
    g = gates(slug); cur = next((s for s in IDS if g[s]["state"] != "approved"), None)
    done = sum(1 for s in IDS if g[s]["state"] == "approved")
    pend = [r for r in requests(slug) if r["status"] == "pending"]
    doing = [s for s in steps(slug) if s["state"] == "doing"]
    if cur is None: nxt = "All stages approved: ready to post."
    elif g[cur]["state"] == "changes": nxt = f"Changes requested on {cur}: the agent is revising."
    elif has_files(slug, cur): nxt = f"Waiting for you: review and approve {cur}."
    else: nxt = f"The agent is preparing {cur}."
    hs = hubstate(slug)
    if hs["state"] != "active": nxt = {"held": "Held: the agent is paused until you resume.", "archived": "Archived.", "aborted": "Aborted."}[hs["state"]]
    waiting = bool(cur) and hs["state"] == "active" and g[cur]["state"] != "changes" and has_files(slug, cur)
    mt = max([os.path.getmtime(f) for f in glob.glob(os.path.join(pj(slug), "*"))] + [0])
    return {"slug": slug, "title": title(slug), "stages": [{"id": s, "state": g[s]["state"]} for s in IDS], "done": done, "current": cur, "next": nxt,
            "spend": ledger(slug)["actual"] or ledger(slug)["est"], "requests": len(pend), "doing": [d.get("label") or d["key"] for d in doing], "updated": mt, "state": hs["state"], "waiting": waiting}
def needs():
    """the owner's queue: spend/publish asks first, then every stage waiting for a review, with what to look at."""
    out = []
    for sl in slugs():
        hs = hubstate(sl)
        if hs["state"] != "active": continue
        for r in requests(sl):
            if r["status"] == "pending": out.append({"kind": "request", "slug": sl, "title": title(sl), "id": r["id"], "what": r["what"], "gate": r["gate"], "cost": r.get("cost", "")})
    for sl in slugs():
        m = summary(sl)
        if not m["waiting"]: continue
        d = detail(sl); i = IDS.index(m["current"]); st = d["stages_full"][i]; nx = d["stages_full"][i + 1] if i + 1 < len(IDS) else None
        out.append({"kind": "review", "slug": sl, "title": m["title"], "stage": {"id": st["id"], "title": st["title"], "short": SHORT[st["id"]]}, "files": st["files"][:60], "can": st["can"], "why": st["why"],
                    "next": ({"id": nx["id"], "title": nx["title"], "spends": nx["id"] in SPENDS} if nx else None), "spend": m["spend"], "done": m["done"]})
    return out
def _detail(slug):
    g = gates(slug); out = summary(slug); prev_ok = True; st = []
    for s, name, desc, pat in STAGES:
        files = []
        for p in pat.split():
            files += [os.path.relpath(f, pj(slug)) for f in glob.glob(os.path.join(pj(slug), p), recursive=True) if os.path.isfile(f)]
        total = len(files); files = sorted(files)[:40]
        can, why = prev_ok, ("" if prev_ok else "Approve the earlier stage first.")
        if can and not files and not has_files(slug, s): can, why = False, "Nothing to approve yet: this stage has no files."
        st.append({"id": s, "title": name, "short": SHORT[s], "hint": HINT[s], "files_total": total, "desc": desc, "state": g[s]["state"], "note": g[s].get("note", ""), "at": g[s].get("at", ""), "can": can, "why": why, "files": files,
                   "activity": [x for x in steps(slug) if x.get("stage") == s or x.get("key") == s]})
        prev_ok = prev_ok and g[s]["state"] == "approved"
    out.update(hubstate=hubstate(slug), activity=timeline(slug), stages_full=st, steps=steps(slug), requests_all=requests(slug), ledger=ledger(slug), comments=comments(slug),
               studio_built=studio_built(), links={"review": f"/launch?slug={slug}&what=review", "studio": f"/launch?slug={slug}&what=studio"})
    return out
summary = memo(_summary); detail = memo(_detail)
def thumb_for(f, w):
    """a small cached JPEG for an image or the first good frame of a video; None if it cannot be made (the page then shows the file name)."""
    w = max(120, min(w, 960)); st = os.stat(f); key = hashlib.sha1(f"{f}|{st.st_mtime_ns}|{st.st_size}|{w}".encode()).hexdigest()[:20]
    d = os.path.join(str(hconf.HOME), "cache", "thumbs"); out = os.path.join(d, key + ".jpg")
    if os.path.exists(out): return out
    os.makedirs(d, exist_ok=True); tmp = out + f".{os.getpid()}.tmp"; ext = f.lower().rsplit(".", 1)[-1]
    try:
        if ext in ("png", "jpg", "jpeg", "webp", "gif"):
            from PIL import Image
            im = Image.open(f)
            if ext in ("jpg", "jpeg"): im.draft("RGB", (w * 2, w * 2))
            im.thumbnail((w, w)); bg = Image.new("RGB", im.size, (20, 20, 22))
            if im.mode in ("RGBA", "LA", "P"): im = im.convert("RGBA"); bg.paste(im, mask=im.split()[3])
            else: bg = im.convert("RGB")
            bg.save(tmp, "JPEG", quality=78, optimize=True)
        elif ext in ("mp4", "webm", "mov"):
            r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "0.8", "-i", f, "-frames:v", "1", "-vf", f"scale={w}:-2", "-q:v", "5", "-f", "image2", tmp], capture_output=True, timeout=20)
            if r.returncode or not os.path.exists(tmp) or os.path.getsize(tmp) == 0: return None
        else: return None
        os.replace(tmp, out); return out
    except Exception:
        try: os.remove(tmp)
        except Exception: pass
        return None
def pulse():
    """a short signature that changes when anything the pages show changes: the page polls this instead of refetching everything."""
    h = hashlib.sha1()
    for sl in slugs():
        base = pj(sl); h.update(sl.encode())
        for n in ("", "gates.json", "requests.json", "steps.json", "hub.json", "activity.jsonl", "ledger.csv", "story.md", "brief.md", "prompts", "moodboard", "storyboard", "assets", "assets/blockout", "takes", "edit", "reviews/comments.jsonl", "edl.md"):
            try: h.update(str(os.stat(os.path.join(base, n)).st_mtime_ns).encode())
            except OSError: h.update(b"-")
    return h.hexdigest()[:16]
def tell_agent(text):
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{hconf.INBOX_PORT}/api/agent/send", data=json.dumps({"cwd": str(hconf.ROOT), "message": text}).encode(), headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=4).read(); return True
    except Exception: return False
def ensure_inbox():
    try: urllib.request.urlopen(f"http://127.0.0.1:{hconf.INBOX_PORT}/api/agent/live", timeout=1)
    except Exception:
        subprocess.Popen([sys.executable, "-I", os.path.join(HERE, "inbox.py"), "serve"], cwd=str(hconf.ROOT), stdout=open(os.path.join(str(hconf.STATE), "inbox.log"), "a"), stderr=subprocess.STDOUT, start_new_session=True)
def gate_cmd(*a):
    r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "gate.py"), *a], capture_output=True, text=True, timeout=300)
    return r.returncode == 0, ((r.stdout or "") + (r.stderr or "")).strip()[-1500:]
CHECKS = {"topic": ["storycheck.py"], "script": ["shotcheck.py", "dialcheck.py"], "3d": ["blockcheck.py", "vfxcheck.py"], "prompts": ["preflight.py"], "moodboard": ["fullboard.py"], "assets": ["covcheck.py"]}
def run_checks(slug, stage):
    res = []
    for c in CHECKS.get(stage, []):
        args = [sys.executable, "-I", os.path.join(HERE, c), slug]
        if c == "preflight.py":
            fs = sorted(glob.glob(os.path.join(pj(slug), "prompts", "*.md")))[:1]
            if not fs: res.append({"tool": c, "ok": True, "out": "no prompt file yet"}); continue
            args = [sys.executable, "-I", os.path.join(HERE, c), fs[0]]
        try: r = subprocess.run(args, capture_output=True, text=True, timeout=120); res.append({"tool": c, "ok": r.returncode == 0, "out": ((r.stdout or "") + (r.stderr or "")).strip()[-900:]})
        except Exception as e: res.append({"tool": c, "ok": False, "out": str(e)})
    return res or [{"tool": "-", "ok": True, "out": "this stage has no automatic checks; read the files and decide"}]
def spawn_unique(name, args, port):
    pf = os.path.join(str(hconf.STATE), f"hub-{name}.pid")
    try: os.kill(int(open(pf).read()), signal.SIGTERM); time.sleep(0.6)
    except Exception: pass
    p = subprocess.Popen(args, cwd=str(hconf.ROOT), stdout=open(os.path.join(str(hconf.STATE), f"hub-{name}.log"), "w"), stderr=subprocess.STDOUT, start_new_session=True)
    open(pf, "w").write(str(p.pid)); time.sleep(1.8); return p
def slug_ok(s): return bool(re.fullmatch(r"[0-9A-Za-z][0-9A-Za-z_.-]*", s or "")) and os.path.isdir(pj(s))
def new_project(name, idea_id=None):
    slug = datetime.date.today().isoformat() + "-" + (re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "daily")[:40]
    d = pj(slug)
    if os.path.exists(d): return None, "a project with that name exists today"
    os.makedirs(d)
    tpl = open(os.path.join(str(hconf.ROOT), "templates", "brief.md"), encoding="utf-8").read().replace("<title>", name, 1)
    idea = ""
    if idea_id:
        try:
            for r in csv.DictReader(open(os.path.join(str(hconf.ROOT), "ideas", "backlog.csv"))):
                if r["id"] == str(idea_id): idea = f"{r['title']}. Hook: {r['hook']}. Proof: {r['proof_source']}."
        except Exception: pass
    if idea: tpl = tpl.replace("## Idea (3 lines)", "## Idea (3 lines)\n" + idea, 1)
    open(os.path.join(d, "brief.md"), "w", encoding="utf-8").write(tpl)
    jw(os.path.join(d, "steps.json"), []); jw(os.path.join(d, "requests.json"), [])
    log(slug, "you", "Created the project" + (f" from idea #{idea_id}" if idea_id else "")); ensure_inbox(); time.sleep(1.2)
    tell_agent(f"[Hub] new project {slug} ({name}). Start the topic stage: write projects/{slug}/story.md" + (f" from this idea: {idea}" if idea else "") + ". Mark steps with tools/hubctl.py; stop at the topic gate for review.")
    return slug, ""
def ideas():
    try: return [{"id": r["id"], "title": r["title"], "family": r["family"], "cost": r["cost_cr"], "status": r["status"]} for r in csv.DictReader(open(os.path.join(str(hconf.ROOT), "ideas", "backlog.csv"))) if r["status"] in ("idea", "ready")]
    except Exception: return []

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, code, data, ct="application/json", cache="no-store"):
        if isinstance(data, (dict, list)): data = json.dumps(data).encode()
        elif isinstance(data, str): data = data.encode()
        gz = len(data) > 1400 and ct.split(";")[0] in ("application/json", "text/html", "application/javascript", "text/css", "text/plain") and "gzip" in (self.headers.get("Accept-Encoding") or "")
        if gz: data = gzip.compress(data, 5)
        self.send_response(code); self.send_header("Content-Type", ct); self.send_header("Content-Length", str(len(data))); self.send_header("Cache-Control", cache); self.send_header("Vary", "Accept-Encoding")
        if gz: self.send_header("Content-Encoding", "gzip")
        self.end_headers(); self.wfile.write(data)
    def file(self, f, ct, cache):
        """a project file with ETag, 304 and Range (so a video starts at once and can be scrubbed)."""
        st = os.stat(f); etag = f'"{st.st_mtime_ns:x}-{st.st_size:x}"'
        if self.headers.get("If-None-Match") == etag: self.send_response(304); self.send_header("ETag", etag); self.send_header("Cache-Control", cache); self.end_headers(); return
        size, a, b, code = st.st_size, 0, st.st_size - 1, 200
        m = re.match(r"bytes=(\d*)-(\d*)$", self.headers.get("Range") or "")
        if m and (m.group(1) or m.group(2)):
            if m.group(1): a = int(m.group(1)); b = int(m.group(2)) if m.group(2) else size - 1
            else: a = max(0, size - int(m.group(2)))
            b = min(b, size - 1)
            if a > b: self.send_response(416); self.send_header("Content-Range", f"bytes */{size}"); self.end_headers(); return
            code = 206
        self.send_response(code); self.send_header("Content-Type", ct); self.send_header("Content-Length", str(b - a + 1)); self.send_header("Accept-Ranges", "bytes"); self.send_header("ETag", etag); self.send_header("Cache-Control", cache)
        if code == 206: self.send_header("Content-Range", f"bytes {a}-{b}/{size}")
        self.end_headers()
        try:
            with open(f, "rb") as fh:
                fh.seek(a); left = b - a + 1
                while left > 0:
                    chunk = fh.read(min(262144, left))
                    if not chunk: break
                    self.wfile.write(chunk); left -= len(chunk)
        except (BrokenPipeError, ConnectionResetError): pass
    def do_GET(self):
        u = self.path.split("?")[0]; q = dict(x.split("=", 1) for x in self.path.split("?", 1)[1].split("&") if "=" in x) if "?" in self.path else {}
        if u == "/": return self.send(200, page().replace("__TOKEN__", TOKEN), "text/html; charset=utf-8")
        if u == "/api/projects": return self.send(200, [summary(s) for s in slugs()])
        if u.startswith("/api/project/"):
            s = u[13:]; return self.send(200, detail(s)) if slug_ok(s) else self.send(404, {"error": "no such project"})
        if u == "/api/ideas": return self.send(200, ideas())
        if u == "/api/doctor":
            r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "doctor.py"), "--json"], capture_output=True, text=True, timeout=60)
            try: return self.send(200, json.loads(r.stdout))
            except Exception: return self.send(200, [])
        if u == "/api/pulse": return self.send(200, {"v": pulse()})
        if u == "/api/needs": return self.send(200, needs())
        if u == "/api/agent":
            try: r = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{hconf.INBOX_PORT}/api/agent/live", timeout=1.5).read())["activity"]["inbox"]
            except Exception: r = {"busy": False, "label": "", "ended": {"text": ""}}
            return self.send(200, {**r, "mode": hconf.COMMENT_MODE})
        if u == "/api/profile": return self.send(200, jl(str(hconf.TASTE), {}) or {})
        if u.startswith("/f/"):
            rel = u[3:]; s, _, sub = rel.partition("/"); f = os.path.realpath(os.path.join(pj(s), urllib.parse.unquote(sub))) if slug_ok(s) else ""
            if not f.startswith(os.path.realpath(pj(s)) + os.sep) or not os.path.isfile(f): return self.send(404, b"no", "text/plain")
            ct = mimetypes.guess_type(f)[0] or "application/octet-stream"
            if f.lower().endswith((".html", ".htm", ".svg", ".xml", ".js", ".md", ".markdown")): ct = "text/plain; charset=utf-8"   # never run agent-written markup on the page that holds the Hub token
            media = ct.startswith(("image/", "video/", "audio/"))
            return self.file(f, ct, "private, max-age=600" if media else "no-cache")      # text revalidates (304); media is cached
        if u.startswith("/t/"):
            rel = u[3:]; s, _, sub = rel.partition("/"); f = os.path.realpath(os.path.join(pj(s), urllib.parse.unquote(sub))) if slug_ok(s) else ""
            if not f.startswith(os.path.realpath(pj(s)) + os.sep) or not os.path.isfile(f): return self.send(404, b"no", "text/plain")
            th = thumb_for(f, int(q.get("w", "480")) if q.get("w", "480").isdigit() else 480)
            if not th: return self.send(404, b"no thumbnail", "text/plain")
            return self.file(th, "image/jpeg", "private, max-age=3600")
        if u == "/kit/marked.umd.js": return self.send(200, open(os.path.join(HERE, "review-assets", "marked.umd.js"), "rb").read(), "application/javascript; charset=utf-8", "public, max-age=86400")
        if u == "/launch":
            s, what = q.get("slug", ""), q.get("what", "")
            if not slug_ok(s): return self.send(404, "no such project", "text/plain")
            host = hconf.PUBLIC_HOST or "127.0.0.1"; sch = "https" if hconf.PUBLIC_HOST else "http"
            if what == "review":
                spawn_unique("review", [sys.executable, "-I", os.path.join(HERE, "review.py"), "serve", s, "--port", "8770"], 8770); tgt = f"{sch}://{host}:8770/"
                try: ok = s in urllib.request.urlopen("http://127.0.0.1:8770/", timeout=3).read().decode("utf-8", "replace")   # the page must be THIS project, not whatever already holds the port
                except Exception: ok = False
                if not ok: return self.send(200, f"<pre style='font:14px system-ui;padding:24px;line-height:1.5'>The review page could not start for {s}.\n\nPort 8770 is probably used by another review page (a different project) or another program.\nClose it, or set another port, then press Full stage review again.\n\nLog: {os.path.join(str(hconf.STATE), 'hub-review.log')}</pre>", "text/html; charset=utf-8")
            elif what == "studio":
                r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "studio.py"), s, "--port", "3015"], capture_output=True, text=True, timeout=90)
                if r.returncode: return self.send(200, f"<pre style='font:14px system-ui;padding:24px'>The Studio could not start:\n\n{(r.stdout + r.stderr)[-1200:]}\n\nIt needs projects/{s}/edit/hf (built by tools/autocut.py) and the Studio build from bootstrap.sh.</pre>", "text/html")
                m = re.search(r"^PORT=(\d+)$", r.stdout, re.M); tgt = f"{sch}://{host}:{m.group(1) if m else 3015}/#project/hf"
            else: return self.send(400, "what?", "text/plain")
            self.send_response(302); self.send_header("Location", tgt); self.end_headers(); return
        self.send(404, {"error": "not found"})
    def do_POST(self):
        u = self.path.split("?")[0]
        try: j = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        except Exception: return self.send(400, {"error": "bad json"})
        _MEMO.clear(); click = self.headers.get("X-Hub-Token") == TOKEN     # only the page knows it: a click, not an agent
        s = j.get("slug", "")
        need = lambda: self.send(403, {"error": "this needs your click in the Hub page (approve/decline/launch are never done by the agent)"})
        if u == "/api/approve" or u == "/api/reject":
            if not click: return need()
            if not slug_ok(s) or j.get("stage") not in IDS: return self.send(400, {"error": "bad project or stage"})
            if hubstate(s)["state"] != "active": return self.send(200, {"ok": False, "out": f"This project is {hubstate(s)['state']}. Resume or restore it first."})
            ok, out = gate_cmd("approve" if u.endswith("approve") else "reject", s, j["stage"], "--note", j.get("note", ""))
            if ok:
                log(s, "you", ("Approved " if u.endswith("approve") else "Asked for changes on ") + j["stage"] + (f": {j.get('note')}" if j.get("note") else ""))
                tell_agent(f"[Hub] the owner {'APPROVED' if u.endswith('approve') else 'asked for CHANGES on'} stage '{j['stage']}' of {s}" + (f": {j.get('note')}" if j.get("note") else "") + ". " +
                           ("Continue with the next stage; stop at its gate." if u.endswith("approve") else "Revise only that stage, re-run its checks, then stop for review. Later stages were reset."))
            return self.send(200, {"ok": ok, "out": out})
        if u == "/api/checks":
            if not slug_ok(s) or j.get("stage") not in IDS: return self.send(400, {"error": "bad"})
            return self.send(200, run_checks(s, j["stage"]))
        if u == "/api/new":
            if not click: return need()
            slug, err = new_project((j.get("title") or "").strip() or "Untitled daily", j.get("idea"))
            return self.send(200 if slug else 400, {"slug": slug, "error": err})
        if u == "/api/request/decide":
            if not click: return need()
            rs = requests(s)
            for r in rs:
                if r["id"] == j.get("id") and r["status"] == "pending":
                    r["status"] = "approved" if j.get("decision") == "approve" else "declined"; r["decided_at"] = now(); r["note"] = j.get("note", "")
                    jw(os.path.join(pj(s), "requests.json"), rs); log(s, "you", f"{r['status'].capitalize()} request #{r['id']}: {r['what']}")
                    tell_agent(f"[Hub] the owner {r['status'].upper()} request #{r['id']} on {s}: \"{r['what']}\"" + (f" ({r['cost']})" if r.get("cost") else "") + (f". Note: {r['note']}" if r["note"] else "") +
                               (". You may proceed, within quote + tools/ledger.py add." if r["status"] == "approved" else ". Do not do it; propose another way."))
                    return self.send(200, {"ok": True})
            return self.send(404, {"error": "no pending request"})
        if u == "/api/message":
            if not click: return need()
            if not slug_ok(s) or not (j.get("text") or "").strip(): return self.send(400, {"error": "write a message first"})
            ok = tell_agent(f"[Hub · {s}] {j['text'].strip()}"); log(s, "you", "To the agent: " + j["text"].strip()[:300])
            return self.send(200, {"ok": ok, "out": "" if ok else "The inbox is not running. Start it with: python3 -I tools/inbox.py serve"})
        if u == "/api/state":
            if not click: return need()
            op = j.get("op"); new = {"hold": "held", "resume": "active", "archive": "archived", "restore": "active", "abort": "aborted"}.get(op)
            if not slug_ok(s) or not new: return self.send(400, {"error": "bad project or op (hold, resume, archive, restore, abort)"})
            why = (j.get("why") or "").strip(); jw(os.path.join(pj(s), "hub.json"), {"state": new, "why": why, "at": now()})
            log(s, "you", {"held": "Held the project", "active": "Resumed the project", "archived": "Archived the project", "aborted": "Aborted the project"}[new] + (f": {why}" if why else ""))
            tell_agent(f"[Hub] the owner {new.upper()} project {s}" + (f": {why}" if why else "") + ". " + {"held": "Pause: do no further work or spend until it is resumed.", "active": "You may continue where you stopped; stop at the next gate.", "archived": "No more work on this project.", "aborted": "Stop and do not spend anything more on this project."}[new])
            return self.send(200, {"ok": True})
        # --- verbs the agent may use (hubctl) ---
        if not slug_ok(s): return self.send(404, {"error": "no such project"})
        if u == "/api/step":
            st = steps(s); key = j.get("key", ""); state = j.get("state", "doing")
            if state not in STEP_STATES: return self.send(400, {"error": f"state must be one of {STEP_STATES}"})
            cur = next((x for x in st if x["key"] == key), None)
            if (cur and cur.get("gate") in GATED or j.get("gate") in GATED) and state in ("doing", "done") and not click:
                return self.send(403, {"error": "a credits/publish step cannot be moved by the agent: use ask (hubctl ask) and wait for the owner's click"})
            if not cur: cur = {"key": key}; st.append(cur)
            cur.update(state=state, at=now()); [cur.__setitem__(k, j[k]) for k in ("label", "note", "stage", "gate") if k in j]; cur.setdefault("label", key)
            jw(os.path.join(pj(s), "steps.json"), st); return self.send(200, {"ok": True})
        if u == "/api/ask":
            rs = requests(s); rid = (max([r["id"] for r in rs]) + 1) if rs else 1
            rs.append({"id": rid, "what": j.get("what", ""), "gate": j.get("gate", "other"), "cost": j.get("cost", ""), "status": "pending", "at": now()})
            jw(os.path.join(pj(s), "requests.json"), rs); return self.send(200, {"ok": True, "id": rid, "msg": f"request #{rid} is waiting in the Hub; stop and tell the owner"})
        self.send(404, {"error": "not found"})

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] != "serve": print(__doc__); sys.exit(0)
    port = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else 8780
    ensure_inbox(); os.makedirs(BASE, exist_ok=True)
    print(f"Project Hub: http://127.0.0.1:{port}" + (f"  (remote: {hconf.url_for(port)})" if hconf.PUBLIC_HOST else ""))
    ThreadingHTTPServer((hconf.BIND, port), H).serve_forever()
