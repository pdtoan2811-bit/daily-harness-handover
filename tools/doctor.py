#!/usr/bin/env python3
"""doctor.py - is this machine ready? Prints PASS/WARN/FAIL per check and the exact fix. Free, local; never prints a secret value.

  python3 -I tools/doctor.py            check everything for the receiver's current level (local/taste/taste.json "level", default 0)
  python3 -I tools/doctor.py --fix      also create missing venvs (asr; cv/rembg with --extras) and the inbox/local folders
  python3 -I tools/doctor.py --json     machine-readable
Exit 1 if any FAIL. Levels: 0 free dailies | 1 AI stills | 2 AI takes | 3 3D + VFX."""
import os, sys, json, shutil, subprocess, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hconf

R = []
def add(level, name, ok, fix="", detail=""): R.append((level, name, ok, fix, detail))
def has(mod):
    r = subprocess.run([sys.executable, "-c", f"import {mod}"], capture_output=True); return r.returncode == 0
def ver(cmd):
    try: return subprocess.run(cmd, capture_output=True, text=True, timeout=20).stdout.splitlines()[0]
    except Exception: return ""
level = 0
try: level = int(json.loads(hconf.TASTE.read_text()).get("level", 0))
except Exception: pass
fix = "--fix" in sys.argv; extras = "--extras" in sys.argv or level >= 3

# level 0: free dailies
add("L0", "python >= 3.11", sys.version_info >= (3, 11), "install Python 3.11+", sys.version.split()[0])
nv = ver(["node", "-v"]); add("L0", "node >= 22", bool(nv) and int(nv.lstrip("v").split(".")[0]) >= 22, "install Node 22+ from nodejs.org", nv)
add("L0", "ffmpeg + ffprobe", bool(shutil.which("ffmpeg") and shutil.which("ffprobe")), "Linux: sudo apt install ffmpeg | macOS: brew install ffmpeg")
for m in ("PIL", "numpy"): add("L0", f"python module {m}", has(m), "run: bash bootstrap.sh   (then restart Claude Code so it picks up .claude/settings.local.json)")
add("L0", "local/ folder (your settings)", hconf.LOCAL.exists(), "bash bootstrap.sh   or: cp -r local.example local")
add("L0", "onboarded (local/taste/taste.json has owner_name)", bool(hconf.taste("owner_name", "")), "open Claude Code here and say: onboard me")
add("L0", "asr venv (captions QA, transcribe)", hconf.have_venv("asr"), "python3 -I tools/doctor.py --fix")
sf = hconf.STUDIO_FORK; add("L1", "comment-mode Studio build (optional: review page works without it)", sf.exists() and (sf.parent.parent / "dist").exists(), "bash bootstrap.sh   (5-10 min, ~1 GB; needs free disk, a full quota stops the build)")
try: urllib.request.urlopen(f"http://127.0.0.1:{hconf.INBOX_PORT}/api/agent/live", timeout=1); up = True
except Exception: up = False
add("L0", f"comment inbox on :{hconf.INBOX_PORT}", True, "", "running" if up else "not running (studio.py starts it when needed)")
# project state files: a half-written JSON file blanks a Hub page, so name it. --fix repairs only the safe ones.
SAFE = {"steps.json": [], "requests.json": [], "hub.json": {}}   # gates.json holds approvals: reported, never reset
badf = []
for pd in sorted(p for p in (hconf.ROOT / "projects").glob("*") if p.is_dir()):
    for fn in ("gates.json", "steps.json", "requests.json", "hub.json"):
        f = pd / fn
        if not f.exists(): continue
        try: json.loads(f.read_text(encoding="utf-8") or "null")
        except Exception:
            if fix and fn in SAFE: f.replace(f.with_name(fn + ".broken")); f.write_text(json.dumps(SAFE[fn])); badf.append(f"{pd.name}/{fn} (reset, copy kept as {fn}.broken)")
            else: badf.append(f"{pd.name}/{fn}")
add("L0", "project state files readable", not badf or fix and all("reset" in b for b in badf), "run doctor --fix (steps/requests/hub are reset, the broken copy is kept); gates.json: restore it from git or re-approve in the Hub", "; ".join(badf[:5]))
try: urllib.request.urlopen("http://127.0.0.1:8780/api/pulse", timeout=1); hup = True
except Exception: hup = False
add("L0", "Project Hub on :8780", True, "", "running" if hup else "not running (start: python3 -I tools/hub.py serve)")
# level 1-2: providers
add("L1", "higgsfield CLI (stills/takes via hfgen)", bool(shutil.which("higgsfield")), "install the Higgsfield CLI and run: higgsfield login   (needed from level 1 if you use Higgsfield)")
add("L1", "GEMINI_API_KEY (optional image backend)", bool(hconf.secret("GEMINI_API_KEY", False)), "add to .env (optional)")
add("L2", "ELEVENLABS_API_KEY (voice/music)", bool(hconf.secret("ELEVENLABS_API_KEY", False)), "add to .env when you want voice-over or a score")
add("L2", "hfgen guard", hconf.HFGEN.exists(), "tools/hfgen.mjs missing: re-copy from the handover")
# level 3
add("L3", "blender (only for tools/blockout.py; kit3d works without)", bool(shutil.which("blender") or os.path.exists(hconf.blender())), "optional: install Blender or set [tools] blender in local/harness.toml")
add("L3", "cv venv (hologram tracking)", hconf.have_venv("cv"), "python3 -I tools/doctor.py --fix --extras")
add("L3", "rembg venv (hologram matte)", hconf.have_venv("rembg"), "python3 -I tools/doctor.py --fix --extras")
add("L3", "depth model da2s.onnx", hconf.DEPTH_MODEL.exists(), "download Depth Anything V2 small (onnx) to " + str(hconf.DEPTH_MODEL))

if fix:
    hconf.LOCAL.mkdir(exist_ok=True)
    for name, pk in (("asr", ["faster-whisper"]),) + ((("cv", ["opencv-python-headless", "numpy"]), ("rembg", ["rembg", "onnxruntime", "scipy", "pillow"])) if extras else ()):
        if not hconf.have_venv(name):
            subprocess.run([sys.executable, "-m", "venv", str(hconf.VENVS / name)]); subprocess.run([hconf.venv_py(name), "-m", "pip", "-q", "install", *pk])
    print("fix pass done; re-checking via a fresh run is recommended")
rank = {"L0": 0, "L1": 1, "L2": 2, "L3": 3}; bad = 0
if "--json" in sys.argv: print(json.dumps([dict(zip(("level", "check", "ok", "fix", "detail"), r)) for r in R], indent=1))
else:
    for lv, name, ok, fx, det in R:
        need = rank[lv] <= level
        tag = "PASS" if ok else ("FAIL" if need else "WARN")
        if tag == "FAIL": bad += 1
        print(f"{tag}  [{lv}] {name}" + (f"  ({det})" if det else "") + ("" if ok else f"\n        fix: {fx}"))
    print(f"\nlevel {level}: {'ready' if not bad else str(bad) + ' blocking issue(s)'}; WARN = needed only at a higher level")
sys.exit(1 if bad else 0)
