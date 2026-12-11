"""vo_snap.py - verified line boundaries for vo_take.py (run with the faster-whisper venv).
For each boundary between two lines of one take, try the measured pauses near the alignment's guess (±1.6 s) and keep the
one where the audio right AFTER it starts with the next line's first words and the audio right BEFORE it ends with the
previous line's last word, as whisper hears them. stdin: {"take", "items":[{"guess","next","prev","cands":[[s,e],..]}]}
stdout: [[s,e] or null, ...]   (owner, 2026-12-04: "the cut on voice is weird and got residues")"""
import sys, json, re, subprocess
from faster_whisper import WhisperModel
J = json.load(sys.stdin); m = WhisperModel("small.en", device="cpu", compute_type="int8", cpu_threads=16)
norm = lambda s: [re.sub(r"[^a-z0-9]", "", w.lower()) for w in s.split() if re.sub(r"[^a-z0-9]", "", w.lower())]
num = {"nine": "9", "ten": "10", "twelve": "12", "thirteen": "13", "eight": "8", "seventythree": "73"}
def heard(a, b):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", J["take"], "-ss", f"{max(0, a):.3f}", "-to", f"{b:.3f}", "/tmp/vo_snap.wav"], check=True)
    return norm(" ".join(s.text for s in m.transcribe("/tmp/vo_snap.wav", language="en", vad_filter=False)[0]))
def same(x, y): x, y = num.get(x, x), num.get(y, y); return x == y or (len(x) > 2 and len(y) > 2 and (x.startswith(y[:3]) or y.startswith(x[:3])))
out = []
for it in J["items"]:
    nxt, prv = norm(it["next"])[:2], norm(it["prev"])[-1:]
    best = None
    for s, e in sorted(it["cands"], key=lambda q: abs((q[0] + q[1]) / 2 - it["guess"])):
        after = heard((s + e) / 2, (s + e) / 2 + 1.3); before = heard((s + e) / 2 - 1.3, (s + e) / 2)
        if after and all(any(same(a, w) for a in after[:3]) for w in nxt[:1]) and before and any(same(b, prv[0]) for b in before[-2:]):
            best = [s, e]; break
    out.append(best)
print(json.dumps(out))
