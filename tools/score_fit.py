"""score_fit.py - re-cut a generated score to a changed edit, act by act (see tools/score.py). No new generation.
  python3 -I tools/score_fit.py <slug>
edit/score/plan.json sections carry "anchor" (a clip n in edit/timeline.json) and optional "off": where that act starts
NOW. Each act keeps its own opening (the hit, the drop, the entrance) and loses its tail; the LAST act keeps its tail
(the button ending). Joins are 0.25 s crossfades. Writes edit/score/score_cut.mp3 (tools/vo_take.py prefers it).
(The Tell 2026-12-04: the voice got tighter, every act moved; the stop on "Call" must still land on the call.)"""
import os, sys, json, subprocess
slug = sys.argv[1]; E = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "projects", slug, "edit")
plan = json.load(open(os.path.join(E, "score", "plan.json"))); T = json.load(open(os.path.join(E, "timeline.json")))
C = {c["n"]: c for c in T["clips"]}; secs = plan["sections"]; XF = .25
# where the music REALLY ends (generated scores end with seconds of silence after the button): the last act ends there,
# so music plays to the last frame (owner, 2026-12-04 at the end card: "music to the end too")
import re as _re
_sd = subprocess.run(["ffmpeg", "-hide_banner", "-i", os.path.join(E, "score", "score.mp3"), "-af", "silencedetect=noise=-45dB:d=0.3", "-f", "null", "-"], capture_output=True, text=True).stderr
_D = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", os.path.join(E, "score", "score.mp3")]))
_st = [float(v) for v in _re.findall(r"silence_start: ([0-9.]+)", _sd)]
AUDIBLE_END = min(_D, (_st[-1] + .35) if _st and _st[-1] > _D - 8 else _D)
def _lvl(t0):
    o = subprocess.run(["ffmpeg", "-hide_banner", "-ss", f"{t0:.2f}", "-t", "0.1", "-i", os.path.join(E, "score", "score.mp3"), "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr
    m = _re.search(r"mean_volume: ([-0-9.]+)", o); return float(m.group(1)) if m else -99
# the final chord's onset: the last jump of >8 dB into a loud window before the music ends
_w = [(t / 10, _lvl(t / 10)) for t in range(int((AUDIBLE_END - 5) * 10), int(AUDIBLE_END * 10))]
CHORD = next((t for (t, v), (_, pv) in zip(reversed(_w[1:]), reversed(_w[:-1])) if v > -24 and v - pv > 8), AUDIBLE_END - 1.5)
RING = 1.3   # the chord lands this long before the last frame and rings out (a soft room tail fills to the end)
o0, acc = [], 0
for s in secs: o0.append(acc); acc += s["duration_ms"] / 1000
SECS = json.load(open(os.path.join(E, "vo", "sections.json"))) if os.path.exists(os.path.join(E, "vo", "sections.json")) else {}
n0 = [(SECS[s["anchor"][4:]] if s["anchor"].startswith("sec:") else C[s["anchor"]]["a"]) + s.get("off", 0) for s in secs]; n0[0] = 0
n0[-1] = max(n0[-1], T["total"] - RING - .3)   # ident = 0.3 s before the chord + the ring; the verdict carries the rest
parts = []
for i, s in enumerate(secs):
    olen = s["duration_ms"] / 1000; nlen = (n0[i + 1] if i + 1 < len(secs) else T["total"]) - n0[i]
    take = min(olen, nlen + (XF if i + 1 < len(secs) else 0))
    if i == len(secs) - 1: a = CHORD - .3; take = nlen; tempo = 1
    else: a = o0[i]
    want = nlen + (XF if i + 1 < len(secs) else 0); tempo = olen / want if want > olen + .05 else 1  # act got LONGER: stretch it (pitch-safe) up to 6 %
    note = f"  stretched x{tempo:.3f}" if tempo != 1 else ""
    if tempo < .94 and i < len(secs) - 1:
        # much longer: the act REPEATS ITS OWN MIDDLE and still ends on its own ending. It used to read on into the next
        # act and past it: The Interrogation's 14.4 s act filled 18.6 s with the score's END-CARD BUTTON and the silence
        # after it, so the music "ended" 4 s early and ran out 1.5 s before the last frame (owner, 2026-12-05 "weird
        # background music", "cut off too soon on the end").
        la, lb = a + .3 * olen, a + .85 * olen
        segs = [(a, lb)]
        tot = lambda ps: sum(y - x for x, y in ps) - XF * (len(ps) - 1)
        while tot(segs + [(la, a + olen)]) < want: segs.append((la, lb))
        segs.append((la + tot(segs + [(la, a + olen)]) - want, a + olen))
        parts.append([(x, y, 1, s.get("level_db", 0)) for x, y in segs]); note = f"  loops its middle x{len(segs) - 2}"
    else:
        parts.append([(a, a + take, tempo, s.get("level_db", 0))])   # "level_db": -18 = a written stop ElevenLabs ignored (The Bridge turn, 2026-12-06)
    print(f'{s["section_name"]:18} was {o0[i]:5.2f}+{olen:5.2f}  now {n0[i]:5.2f}+{nlen:5.2f}' + note)
parts = [p for act in parts for p in act]
src = os.path.join(E, "score", "score.mp3"); f = []
for i, (a, b, tp, lv) in enumerate(parts): f.append(f"[0:a]atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS{f',atempo={tp:.4f}' if tp != 1 else ''}{f',volume={lv}dB' if lv else ''}[p{i}]")
f[-1] = f[-1].replace(f"[p{len(parts) - 1}]", f",apad=pad_dur=2,aecho=0.8:0.85:90|170|260:0.45|0.32|0.22,atrim=0:{parts[-1][1] - parts[-1][0]:.3f},afade=t=out:st={parts[-1][1] - parts[-1][0] - .35:.3f}:d=0.35[p{len(parts) - 1}]")
cur = "p0"
for i in range(1, len(parts)): f.append(f"[{cur}][p{i}]acrossfade=d={XF}:c1=tri:c2=tri[j{i}]"); cur = f"j{i}"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-filter_complex", ";".join(f), "-map", f"[{cur}]", "-c:a", "libmp3lame", "-b:a", "192k", os.path.join(E, "score", "score_cut.mp3")], check=True)
print("score_cut.mp3", round(float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", os.path.join(E, "score", "score_cut.mp3")])), 2), "s for a", T["total"], "s film")
