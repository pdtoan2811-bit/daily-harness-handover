#!/usr/bin/env python3
"""studio.py - the DEFAULT preview of a cut: Hyperframes Studio with COMMENT MODE (the patched build installed by bootstrap.sh into
$HARNESS_HOME/studio-fork). Press C (or right-click -> Comment...), click the video, type, Cmd+Enter: the notes (moment, element,
frame) go to the comment inbox (tools/inbox.py, started here if it is not running): inbox/INBOX.md + projects/SLUG/reviews/comments.jsonl.

  python3 -I tools/studio.py SLUG [--port 3015] [--dir hf] [--stop]

Serves projects/SLUG/edit/hf (built by tools/autocut.py) on a stable port. Open to other devices only through
local/harness.toml [studio] public_host / bind (put your own VPN/Tailscale/reverse proxy + auth in front)."""
import os, sys, json, subprocess, time, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import hconf
FORK = str(hconf.STUDIO_FORK)
if not os.path.exists(FORK): sys.exit(f"studio fork not installed ({FORK}). Run: bash bootstrap.sh   (or python3 -I tools/doctor.py)")
slug = sys.argv[1]; P = os.path.join(HERE, "..", "projects", slug); HFD = os.path.realpath(os.path.join(P, "edit", sys.argv[sys.argv.index("--dir") + 1] if "--dir" in sys.argv else "hf"))   # --dir pitch_ins: a pitch beside the film (own --port)
port = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else 3015
sid = "inbox"; cwd = str(hconf.ROOT); dash = f"http://127.0.0.1:{hconf.INBOX_PORT}"
def inbox_up():
    try: return urllib.request.urlopen(dash + "/api/agent/live", timeout=2).status == 200
    except Exception: return False
if not inbox_up() and "--stop" not in sys.argv:
    subprocess.Popen([sys.executable, "-I", os.path.join(HERE, "inbox.py"), "serve"], cwd=str(hconf.ROOT), stdout=open(os.path.join(str(hconf.STATE), "inbox.log"), "a"), stderr=subprocess.STDOUT, start_new_session=True); time.sleep(1)

def kill_port(p):
    r = subprocess.run(["lsof", "-nP", f"-iTCP:{p}", "-sTCP:LISTEN", "-t"], capture_output=True, text=True)
    for pid in r.stdout.split():
        cmd = subprocess.run(["ps", "-o", "command=", "-p", pid], capture_output=True, text=True).stdout
        if "hyperframes" in cmd and "preview" in cmd: os.kill(int(pid), 15)
base = dict(os.environ, NODE_ENV="", PORT="", HYPERFRAMES_NO_TELEMETRY="1", DO_NOT_TRACK="1", HYPERFRAMES_SKIP_SKILLS="1", HYPERFRAMES_NO_UPDATE_CHECK="1")
subprocess.run(["node", FORK, "preview", "--stop"], cwd=HFD, env=base, capture_output=True)
kill_port(port)
if "--stop" in sys.argv: print("stopped"); sys.exit(0)
time.sleep(1)
follow = ("These notes came from the Hyperframes Studio of the daily short " + slug + ". FIX FIRST: make the changes the notes ask for "
          "(prompts / takes / autocut / inserts), rebuild with python3 -I tools/autocut.py " + slug + ", re-open with python3 -I tools/studio.py " + slug +
          " so the owner can look again. Any credit spend still needs quote + ledger + the owner's OK. Log a LESSONS.md line for anything general.")
env = dict(base, PWD=HFD, INBOX_SESSION=sid, INBOX_CWD=cwd, INBOX_URL=dash, INBOX_LABEL="Inbox", INBOX_FOLLOWUP=follow)
log = open(os.path.join(HFD, ".preview.log"), "w")
subprocess.Popen(["node", FORK, "preview", "--foreground", "--no-open", "--port", str(port)] + (["--host", hconf.BIND] if hconf.BIND != "127.0.0.1" else []), cwd=HFD, env=env, stdout=log, stderr=log, start_new_session=True)
def ok(u):
    try:
        import ssl; return urllib.request.urlopen(u, timeout=4, context=ssl._create_unverified_context()).status == 200
    except Exception: return False
import re
def real_port():
    """Hyperframes moves to the next free port when the asked one is taken and says so only in its log."""
    try: m = re.search(r"using (\d+) instead|Server\s+http://localhost:(\d+)", open(os.path.join(HFD, ".preview.log")).read())
    except Exception: m = None
    return int(next(g for g in m.groups() if g)) if m else port
for _ in range(60):
    if ok(f"http://127.0.0.1:{real_port()}/"): break
    time.sleep(0.7)
port = real_port()
if not ok(f"http://127.0.0.1:{port}/"):
    log_tail = ""
    try: log_tail = open(os.path.join(HFD, ".preview.log")).read()[-900:]
    except Exception: pass
    sys.exit(f"The Studio did not start (nothing answers on port {port}).\nLog: {os.path.join(HFD, '.preview.log')}\n{log_tail}")
name = os.path.basename(HFD)
print(f"Studio for {slug} (comments go to the inbox: inbox/INBOX.md)\n  here:    http://127.0.0.1:{port}/#project/{name}" + (f"\n  remote:  {hconf.url_for(port, '/#project/' + name)}" if hconf.PUBLIC_HOST else "") + "\n"
      "  select something -> C (or right-click -> Comment...) - type - Enter save - Cmd+Enter send - C with nothing selected = click-anywhere")
print(f"PORT={port}")
