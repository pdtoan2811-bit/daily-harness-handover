#!/usr/bin/env python3 -I
"""test_imggen: agy never gets more than 3 refs (warns, drops the rest), honest telemetry, gemini backend is dry-run unless --yes. Nothing is generated (agy and the network are faked)."""
import importlib.util, io, json, os, pathlib, sys, tempfile, contextlib
R = pathlib.Path(__file__).resolve().parent.parent
sp = importlib.util.spec_from_file_location("imggen", R / "tools/imggen.py"); I = importlib.util.module_from_spec(sp); sp.loader.exec_module(I)
tmp = pathlib.Path(tempfile.mkdtemp()); bad = []
def ok(c, m):
    if not c: bad.append(m)
refs = []
for n in range(5): f = tmp / f"r{n}.png"; f.write_bytes(b"x"); refs.append(str(f))
seen = {}; logs = []
class P:  # fake CompletedProcess
    stdout = json.dumps({"conversation_id": "c1", "response": "no path"}); stderr = ""; returncode = 0
def fake_run(cmd, **k): seen["cmd"] = cmd; return P()
I.subprocess.run = fake_run; I.check_agy_quota = lambda force=False: None; I._log_agy_usage = lambda d: logs.append(d)
err = io.StringIO()
with contextlib.redirect_stderr(err): r, m = I.generate_agy("p", str(tmp / "o.png"), refs=refs, skip_quota_check=True)
instr = seen["cmd"][2]
ok(sum(1 for l in instr.splitlines() if l.startswith("Reference image #")) == 3 and "r3.png" not in instr and "r2.png" in instr, f"agy instruction must list exactly 3 refs: {instr[:300]}")
ok("WARN" in err.getvalue() and "r3.png" in err.getvalue() and "gemini" in err.getvalue(), f"no warning for dropped refs: {err.getvalue()}")
ok(logs and "unknown" in logs[0].get("image_model", "") and logs[0]["refs"] == 3, f"telemetry must not claim a model: {logs}")
os.environ.pop("GEMINI_API_KEY", None)
r, m = I.generate("a cafe", str(tmp / "g.png"), backend="gemini", refs=refs[:2], cost=False, yes=False); ok(r and "DRY-RUN" in m and "2 refs" in m, f"gemini without --yes must only quote: {m}")
r, m = I.generate("a cafe", str(tmp / "g.png"), backend="gemini", refs=refs[:2], yes=True); ok(not r and "GEMINI_API_KEY" in m, f"gemini --yes without a key must refuse: {m}")
try: I.generate("p", str(tmp / "x.png"), backend="nope"); ok(False, "unknown backend accepted")
except ValueError as e: ok("gemini" in str(e), f"error should list backends: {e}")
print("imggen tests: " + ("OK" if not bad else f"{len(bad)} FAIL {bad}")); sys.exit(1 if bad else 0)
