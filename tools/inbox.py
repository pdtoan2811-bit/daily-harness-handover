#!/usr/bin/env python3
"""inbox.py - the comment inbox: where Studio comments and review-page decisions land. Local, free, stdlib only. (!help)

The Hyperframes Studio comment mode and tools/review.py POST to a tiny API (/api/agent/send, /api/fs/paste, /api/agent/live).
This process answers it, so the studio fork needs no change and nothing depends on any chat app.

  python3 -I tools/inbox.py serve [--port 3055]

Where a message goes (local/harness.toml  [comments] mode):
  file    (default) appended to  <project>/reviews/comments.jsonl  AND  inbox/INBOX.md  (newest last, with a "copy as prompt" block).
          Open that file in your agent (Claude Code etc.) and say "act on the inbox".
  claude  as above, then runs  `claude -p "<message>" --continue`  in the repo, so your Claude Code session acts on it. Opt-in.
Frames pasted by the Studio land in inbox/frames/.
"""
import os, sys, json, time, subprocess, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hconf

INBOX = hconf.ROOT / "inbox"; FRAMES = INBOX / "frames"
BUSY = {"v": False, "label": None, "last": None}

def deliver(msg, cwd):
    FRAMES.mkdir(parents=True, exist_ok=True)
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    with open(INBOX / "INBOX.md", "a") as f:
        f.write(f"\n\n---\n## {ts}\n\n{msg}\n")
    proj = None
    for line in msg.splitlines():
        if line.startswith("project: "): proj = line[9:].strip()
    # review-page messages name the slug in the text: [Review] ... of <slug> ...
    base = pathlib_p(proj) if proj else None
    if base is None:
        import re
        m = re.search(r"of ([0-9]{4}-[0-9]{2}-[0-9]{2}-[\w-]+)", msg)
        if m: base = hconf.ROOT / "projects" / m.group(1)
    if base and base.exists():
        # a studio project dir is <slug>/edit/hf: climb to projects/<slug>
        parts = base.parts
        if "projects" in parts:
            i = parts.index("projects"); base = pathlib_p(*parts[: i + 2])
        (base / "reviews").mkdir(exist_ok=True)
        with open(base / "reviews" / "comments.jsonl", "a") as f: f.write(json.dumps({"ts": ts, "message": msg}) + "\n")
    if hconf.COMMENT_MODE == "claude":
        def run():
            BUSY.update(v=True, label="claude is acting on your comments")
            try:
                r = subprocess.run(["claude", "-p", msg, "--continue"], cwd=str(hconf.ROOT), capture_output=True, text=True, timeout=1800)
                BUSY["last"] = (r.stdout or r.stderr or "").strip()[:300]
            except Exception as e: BUSY["last"] = f"claude failed: {e}"
            BUSY.update(v=False, label=None)
        threading.Thread(target=run, daemon=True).start()
    return True

def pathlib_p(*a):
    import pathlib; return pathlib.Path(*a)

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def j(self, code, obj):
        d = json.dumps(obj).encode(); self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(d))); self.end_headers(); self.wfile.write(d)
    def do_GET(self):
        if self.path.startswith("/api/agent/live"):
            return self.j(200, {"activity": {"inbox": {"busy": BUSY["v"], "label": BUSY["label"], "ended": {"text": BUSY["last"] or "saved to inbox/INBOX.md"}}}})
        self.j(200, {"ok": True, "inbox": str(INBOX / "INBOX.md"), "mode": hconf.COMMENT_MODE})
    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0); body = self.rfile.read(n)
        if self.path.startswith("/api/fs/paste"):
            FRAMES.mkdir(parents=True, exist_ok=True); f = FRAMES / f"frame-{int(time.time()*1000)}.jpg"; f.write_bytes(body)
            return self.j(200, {"path": str(f)})
        if self.path.startswith("/api/agent/send"):
            try: d = json.loads(body)
            except Exception: return self.j(400, {"ok": False, "error": "bad json"})
            return self.j(200, {"ok": bool(deliver(d.get("message", ""), d.get("cwd"))), "mode": hconf.COMMENT_MODE})
        self.j(404, {"ok": False})

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] != "serve": print(__doc__); sys.exit(0)
    port = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else hconf.INBOX_PORT
    print(f"inbox on http://127.0.0.1:{port}  mode={hconf.COMMENT_MODE}  file={INBOX/'INBOX.md'}")
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
