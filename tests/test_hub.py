"""Hub tests (standalone: python3 -I tests/test_hub.py). Uses a temp projects dir; never touches real projects."""
import os, sys, json, tempfile, threading, urllib.request, urllib.error
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import hub
tmp = tempfile.mkdtemp(); hub.BASE = tmp; os.makedirs(os.path.join(tmp, "2026-01-01-demo"))
open(os.path.join(tmp, "2026-01-01-demo", "story.md"), "w").write("# Demo\n")
from http.server import ThreadingHTTPServer
srv = ThreadingHTTPServer(("127.0.0.1", 0), hub.H); port = srv.server_address[1]; threading.Thread(target=srv.serve_forever, daemon=True).start()
def call(path, body=None, token=False):
    h = {"Content-Type": "application/json"}; 
    if token: h["X-Hub-Token"] = hub.TOKEN
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=json.dumps(body).encode() if body is not None else None, headers=h)
    try: r = urllib.request.urlopen(req); return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e: return e.code, json.loads(e.read())
S = "2026-01-01-demo"; ok = True
def check(name, cond):
    global ok; ok &= bool(cond); print(("PASS " if cond else "FAIL ") + name)
c, d = call("/api/projects"); check("lists the project", c == 200 and d[0]["slug"] == S and d[0]["done"] == 0)
c, d = call("/api/project/" + S); check("detail has 8 stages", c == 200 and len(d["stages_full"]) == 8 and d["stages_full"][1]["can"] is False)
c, d = call("/api/approve", {"slug": S, "stage": "topic"}); check("approve without the page token is refused", c == 403)
c, d = call("/api/new", {"title": "x"}); check("new project without token is refused", c == 403)
c, d = call("/api/step", {"slug": S, "key": "k", "state": "doing", "label": "Writing"}); check("agent can mark a step", c == 200)
c, d = call("/api/step", {"slug": S, "key": "pay", "state": "doing", "gate": "credits"}); check("agent cannot start a credits step", c == 403)
c, d = call("/api/ask", {"slug": S, "what": "3 takes", "gate": "credits", "cost": "50"}); check("ask creates request #1", c == 200 and d["id"] == 1)
c, d = call("/api/request/decide", {"slug": S, "id": 1, "decision": "approve"}); check("decide needs the token", c == 403)
c, d = call("/api/request/decide", {"slug": S, "id": 1, "decision": "approve"}, token=True); check("decide with token works", c == 200)
c, d = call("/api/project/../x"); check("path traversal refused", c == 404)
sys.exit(0 if ok else 1)
