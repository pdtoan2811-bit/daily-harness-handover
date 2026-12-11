#!/usr/bin/env python3
"""transcribe.py - hear what a take actually SAYS (free, local, faster-whisper small.en).

Usage: python3 -I tools/transcribe.py <slug> <take.mp4> [--prompt prompts/g_A.md]

Prints each spoken phrase with its seconds, writes takes/<take>.words.json, and flags:
  - RUN-ON: two script lines with less than 0.6 s between them
  - LATE / EARLY: a line heard more than 0.6 s from its scripted second (it may fall in the next shot)
  - FAST: a phrase above 3.2 words/s (natural speech in drama is about 2-3)
  - MISSING / CHANGED: a script line (from the prompt's AUDIO quotes) not heard as written
owner, 2026-12-05: "the dialogue is really weird" -> take A said "No comment. He won't talk. His
store will. Now." in one 3.5 s run. Run this on every take before it goes to review.
Needs the asr venv (python3 -I tools/doctor.py --fix).
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import hconf
import json, os, re, subprocess, sys, tempfile, wave, argparse, difflib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import say

VENV = hconf.venv_py("asr")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

WORKER = r'''
import sys, json, wave, numpy as np
from faster_whisper import WhisperModel
w = wave.open(sys.argv[1]); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
m = WhisperModel("small.en", compute_type="int8")
segs, _ = m.transcribe(a, word_timestamps=True)
out = []
for s in segs:
    out.append({"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip(),
                "words": [{"w": x.word.strip(), "s": round(x.start, 2), "e": round(x.end, 2)} for x in (s.words or [])]})
print(json.dumps(out))
'''

def norm(t):
    return re.sub(r"[^a-z' ]", "", t.lower()).split()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slug"); ap.add_argument("take"); ap.add_argument("--prompt")
    a = ap.parse_args()
    proj = a.slug if os.path.isdir(a.slug) else os.path.join(ROOT, "projects", a.slug)
    src = a.take if os.path.isfile(a.take) else os.path.join(proj, "takes", a.take)
    if not os.path.exists(VENV):
        sys.exit("needs the asr venv: python3 -I tools/doctor.py --fix")
    with tempfile.TemporaryDirectory() as td:
        wav = os.path.join(td, "a.wav"); wk = os.path.join(td, "w.py")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", src, "-ac", "1", "-ar", "16000", wav], check=True)
        open(wk, "w").write(WORKER)
        r = subprocess.run([VENV, "-I", wk, wav], capture_output=True, text=True)
        if r.returncode:
            sys.exit(r.stderr[-800:])
        segs = json.loads(r.stdout.strip().splitlines()[-1])
    json.dump(segs, open(src[:-4] + ".words.json", "w"), indent=1)
    words = [w for s in segs for w in s["words"]]
    for s in segs:
        n = len(s["text"].split()); d = max(s["end"] - s["start"], 0.01)
        flag = "  FAST" if n / d > 3.2 and n >= 4 else ""
        print(f"{s['start']:5.2f}-{s['end']:5.2f}  {s['text']}{flag}")
    if not a.prompt:
        return
    ptxt = open(a.prompt if os.path.isfile(a.prompt) else os.path.join(proj, a.prompt), encoding="utf-8").read()
    audio = ptxt.split("AUDIO", 1)[-1].split("HOLD FOR", 1)[0]
    lines = [(float(m.group(1)), m.group(2)) for m in re.finditer(r"^\s*(\d+(?:\.\d+)?)s[^\"\n]*\"([^\"]+)\"", audio, re.M)]
    heard = [norm(w["w"])[0] if norm(w["w"]) else "" for w in words]
    print("\nscript vs heard:")
    spans = []
    for t, line in lines:
        target = norm(line)
        best, bi = 0, None
        for i in range(len(heard)):
            r_ = difflib.SequenceMatcher(None, target, heard[i:i + len(target)]).ratio()
            if r_ > best: best, bi = r_, i
        if bi is None or best < 0.5:
            print(f"  MISSING  {t:5.2f}s  \"{line}\""); continue
        ws = words[bi:bi + len(target)]
        got = " ".join(w["w"] for w in ws)
        tag = "ok     " if best > 0.85 else "CHANGED"
        if abs(ws[0]["s"] - t) > 0.6:
            tag = "LATE   " if ws[0]["s"] > t else "EARLY  "
        print(f"  {tag}  {t:5.2f}s -> heard {ws[0]['s']:5.2f}-{ws[-1]['e']:5.2f}  \"{line}\"" + ("" if best > 0.85 else f"  (heard: {got})"))
        ctx = " ".join(w["w"] for w in words[max(0, bi - 2):bi + len(target) + 2])
        for b in say.missaid(line, ctx):
            print(f"  MISSAID  {b}: heard \"{got}\" (tools/say.py: respell it in the prompt; never ship a misspoken brand)")
        spans.append((ws[0]["s"], ws[-1]["e"], line))
    spans.sort()
    # takes/<take>.lines.json: the SCRIPT's words at the HEARD time. autocut captions use it, so a misheard brand
    # ("E-cishion") or three lines merged into one whisper segment never reach the screen (the owner Studio 2026-12-05 "???")
    json.dump([{"start": s, "end": e, "text": l} for s, e, l in spans], open(src[:-4] + ".lines.json", "w"), indent=1)
    for (s1, e1, l1), (s2, e2, l2) in zip(spans, spans[1:]):
        if s2 - e1 < 0.6:
            print(f"  RUN-ON   \"{l1}\" -> \"{l2}\": {s2 - e1:.2f} s gap (want 0.6-0.8 s for a new speaker)")

if __name__ == "__main__":
    main()
