#!/usr/bin/env python3
"""storybench.py - the owner rates story ideas: each idea's BRIEF and DETAILED STORY, one by one. Local, free, stdlib only.

  python3 -I tools/storybench.py serve BENCH [--port 8771]     http://127.0.0.1:8771
BENCH is a folder under ideas/bench/ (e.g. 2026-12-04). Each idea is one markdown file (idea-1.md ...) with two sections:
  ## Brief            (logline, trope, why fresh: what he rates first)
  ## Detailed story   (beat sheet with seconds, plants and payoffs, analogy table)
A rating (1-5 + note) is saved to ideas/bench/BENCH/ratings.jsonl and posted to the inbox (tools/inbox.py).
Same look as review.py (kit CSS in tools/review-assets, markdown rendered by marked).
"""
import sys, os, json, glob, html, re, datetime, urllib.request, mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
HERE = os.path.dirname(os.path.abspath(__file__)); ASSETS = os.path.join(HERE, "review-assets")
bench = sys.argv[2]; port = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else 8771
D = os.path.join(HERE, "..", "ideas", "bench", bench)
esc = html.escape

def ideas():
    out = []
    for f in sorted(glob.glob(os.path.join(D, "idea-*.md"))):
        t = open(f, encoding="utf-8").read()
        title = (re.search(r"^#\s+(.*)", t, re.M) or [None, os.path.basename(f)])[1]
        def sec(name):
            m = re.search(rf"^##\s+{name}[^\n]*\n(.*?)(?=^##\s+(?:Brief|Detailed story)\b|\Z)", t, re.S | re.M | re.I)
            return m.group(1).strip() if m else ""
        out.append(dict(id=os.path.basename(f)[:-3], title=title, brief=sec("Brief"), story=sec("Detailed story")))
    return out

def ratings():
    p = os.path.join(D, "ratings.jsonl"); r = {}
    if os.path.exists(p):
        for l in open(p):
            try: j = json.loads(l); r[(j["idea"], j["part"])] = j
            except Exception: pass
    return r

def notify(text):
    import sys as _s; _s.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import hconf
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{hconf.INBOX_PORT}/api/agent/send", data=json.dumps({"cwd": str(hconf.ROOT), "message": text}).encode(), headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=8).read(); return True, "sent to the inbox"
    except Exception as e: return False, f"inbox not running ({e}); saved only"

def page():
    ids, rs = ideas(), ratings()
    intro = open(os.path.join(D, "README.md"), encoding="utf-8").read() if os.path.exists(os.path.join(D, "README.md")) else ""
    cards = ""
    for n, i in enumerate(ids):
        for part, label, body in (("brief", "Brief", i["brief"]), ("story", "Detailed story", i["story"])):
            r = rs.get((i["id"], part)); got = f'<span class="got">You gave {r["score"]}/5{(": " + esc(r["note"])) if r.get("note") else ""}</span>' if r else ""
            stars = "".join(f'<button class="s{" on" if r and int(r["score"]) >= k else ""}" data-k="{k}">{k}</button>' for k in range(1, 6))
            cards += f'''<section class="card" data-idea="{i["id"]}" data-part="{part}"><div class="k-eyebrow k-type-eyebrow"><span class="k-eyebrow-dot"></span>Idea {n+1} of {len(ids)} · {label}</div>
<h2>{esc(i["title"])}</h2><div class="md" data-md="{esc(body, quote=True)}"></div>
<div class="rate"><span>Rate the {label.lower()}:</span>{stars}<input class="note" placeholder="what works, what doesn't (optional)" value="{esc(r["note"]) if r and r.get("note") else ""}"><button class="send k-btn">Save</button>{got}<span class="msg"></span></div></section>'''
    return f'''<!doctype html><html><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Story bench · {esc(bench)}</title>
<link rel="stylesheet" href="/kit/core.css"><link rel="stylesheet" href="/kit/c/Button.css"><link rel="stylesheet" href="/kit/c/Eyebrow.css"><link rel="stylesheet" href="/kit/flat.css" data-kit-pack>
<style>
body{{margin:0;background:var(--k-ground,#f6f6f3);color:var(--k-ink);font-family:var(--k-font-sans,Inter,system-ui,sans-serif);line-height:1.6;font-size:17px}}
main{{max-width:860px;margin:0 auto;padding:28px 20px 120px}} h1{{font-size:28px;margin:6px 0 4px}} .intro{{color:var(--k-ink-2,#555)}}
.card{{background:#fff;border:1px solid var(--k-line,#e4e4df);border-radius:14px;padding:22px 24px;margin:22px 0}}
.card h2{{margin:4px 0 10px;font-size:22px}} .md table{{border-collapse:collapse;width:100%;font-size:15px;margin:10px 0}}
.md th,.md td{{border-bottom:1px solid var(--k-line,#e4e4df);padding:6px 8px;text-align:left;vertical-align:top}} .md th{{font-weight:600}}
.md h3,.md h4{{margin:18px 0 6px}} .rate{{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:16px;padding-top:14px;border-top:1px dashed var(--k-line,#ddd)}}
.rate .s{{width:38px;height:38px;border-radius:50%;border:1px solid var(--k-line,#ccc);background:#fff;font-weight:600;cursor:pointer}}
.rate .s.on{{background:var(--k-accent,#1f5c4a);color:#fff;border-color:transparent}} .note{{flex:1;min-width:220px;padding:8px 10px;border:1px solid var(--k-line,#ccc);border-radius:8px;font:inherit;font-size:15px}}
.got,.msg{{font-size:14px;color:var(--k-ink-2,#666)}}
</style></head><body><main><div class="k-eyebrow k-type-eyebrow"><span class="k-eyebrow-dot"></span>Story bench · {esc(bench)}</div><h1>Rate each brief, then each detailed story</h1>
<div class="md intro" data-md="{esc(intro, quote=True)}"></div>{cards}</main>
<script src="/kit/marked.umd.js"></script><script>
document.querySelectorAll('.md').forEach(e=>e.innerHTML=marked.parse(e.dataset.md||''));
document.querySelectorAll('.card').forEach(c=>{{let k=0;c.querySelectorAll('.s').forEach(b=>{{if(b.classList.contains('on'))k=+b.dataset.k;b.onclick=()=>{{k=+b.dataset.k;c.querySelectorAll('.s').forEach(x=>x.classList.toggle('on',+x.dataset.k<=k))}}}});
c.querySelector('.send').onclick=async()=>{{if(!k){{c.querySelector('.msg').textContent='pick 1 to 5 first';return}}
const r=await fetch('/rate',{{method:'POST',body:JSON.stringify({{idea:c.dataset.idea,part:c.dataset.part,score:k,note:c.querySelector('.note').value}})}});const j=await r.json();
c.querySelector('.msg').textContent=j.ok?('Saved'+(j.delivered?' and sent to the chat':' ('+j.note+')')):'not saved';}}}});
</script></body></html>'''

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, code, data, ct="text/html; charset=utf-8"):
        self.send_response(code); self.send_header("Content-Type", ct); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
    def do_GET(self):
        if self.path.startswith("/kit/"):
            f = os.path.realpath(os.path.join(ASSETS, self.path[5:].split("?")[0]))
            if not f.startswith(os.path.realpath(ASSETS)) or not os.path.isfile(f): return self.send(404, b"no")
            return self.send(200, open(f, "rb").read(), mimetypes.guess_type(f)[0] or "application/octet-stream")
        self.send(200, page().encode())
    def do_POST(self):
        j = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        valid = {i["id"]: i["title"] for i in ideas()}
        if j.get("idea") not in valid or j.get("part") not in ("brief", "story") or not 1 <= int(j.get("score", 0)) <= 5:
            return self.send(400, b'{"ok":false}', "application/json")
        rec = dict(ts=datetime.datetime.now().isoformat(timespec="seconds"), idea=j["idea"], part=j["part"], score=int(j["score"]), note=j.get("note", "")[:2000])
        open(os.path.join(D, "ratings.jsonl"), "a").write(json.dumps(rec) + "\n")
        part = "brief" if rec["part"] == "brief" else "detailed story"
        dl, dm = notify(f'[Story bench {bench}] the owner rated the {part} of {rec["idea"]} ("{valid[rec["idea"]]}"): {rec["score"]}/5. Note: {rec["note"] or "(none)"}. '
                        f'Log what this teaches about the story method (tools/storycheck.py) and wait for the rest of his ratings before rewriting.')
        self.send(200, json.dumps({"ok": True, "delivered": dl, "note": dm}).encode(), "application/json")

if __name__ == "__main__" and sys.argv[1] == "serve":
    print(f"story bench {bench}: http://127.0.0.1:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
