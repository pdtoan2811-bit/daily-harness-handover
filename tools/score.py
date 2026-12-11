"""score.py - generate a short's score with ElevenLabs Music from edit/score/plan.json (see tools/score.py).
  python3 -I tools/score.py <slug> [--regen]
plan.json = ElevenLabs composition plan {positive_global_styles, negative_global_styles, sections:[{section_name,
positive_local_styles, negative_local_styles, duration_ms, lines: []}]}.
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import hconf
import os, re, sys, json, urllib.request, urllib.error
slug = sys.argv[1]
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "projects", slug, "edit", "score")
plan = json.load(open(os.path.join(D, "plan.json"))); out = os.path.join(D, "score.mp3")
if os.path.exists(out) and "--regen" not in sys.argv: sys.exit(f"exists: {out} (--regen to retake)")
key = hconf.secret("ELEVENLABS_API_KEY")
# ElevenLabs takes only its own section keys (anchor/off are score_fit.py's) and every section >= 3000 ms (422 otherwise)
secs = [{k: s[k] for k in ("section_name", "positive_local_styles", "negative_local_styles", "duration_ms", "lines")} for s in plan["sections"]]
short = [s["section_name"] for s in secs if s["duration_ms"] < 3000]
if short: sys.exit(f"sections under 3000 ms (ElevenLabs minimum): {short}")
body = {"composition_plan": {"positive_global_styles": plan["positive_global_styles"], "negative_global_styles": plan["negative_global_styles"], "sections": secs}, "model_id": "music_v1"}
print("length", sum(s["duration_ms"] for s in plan["sections"]) / 1000, "s ·", len(plan["sections"]), "sections")
req = urllib.request.Request("https://api.elevenlabs.io/v1/music?output_format=mp3_44100_192", data=json.dumps(body).encode(),
                             headers={"xi-api-key": key, "Content-Type": "application/json"})
try: data = urllib.request.urlopen(req, timeout=600).read(); open(out, "wb").write(data)   # no empty file left on a failure
except urllib.error.HTTPError as e: sys.exit(f"ElevenLabs {e.code}: {e.read()[:400]}")
import subprocess
subprocess.run([sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "ledger.py"), "voice", "--slug", slug, "--kind", "music",
                "--desc", f"score {sum(s['duration_ms'] for s in plan['sections']) / 1000:.0f}s music_v1", "--chars", "0"], check=False)
print("wrote", out)
