"""vo_take.py - the SOUND of a daily short: one continuous voice take per voice, placed on the picture, subtitles from
whisper, the takes' own audio (chips, room) and the score underneath.
owner, 2026-12-04: line-by-line voice was "boring and fragmented as hell"; "render the whole voice line and fit subtitle by
whisper"; then "turn on the clip sound for sound effect" + a trope-fitted score (tools/score.py).

  python3 -I tools/vo_take.py <slug> [--dry] [--patch] [--over-cap] [--retake <voice-name>] [--bed path] [--music-gain 0.30] [--sfx-gain 0.55]

projects/<slug>/edit/vo/script.json {voices:{name:id}, sections:[{id, voice, text, anchor, off, fit?}]}
  anchor = a clip n in edit/timeline.json (autocut --full writes it: "s0" a take, "5" an insert); off = seconds into it.
  A section starts at anchor+off, or right after the previous line (+0.2 s) if that is later. fit = an insert that lasts
  until this line ends (+0.4 s): the picture flexes to the read, never the voice.
Steps: 1 one ElevenLabs v3 call per voice (sections joined by paragraph breaks) -> take_<voice>.mp3
       2 faster-whisper large-v3 word times -> whisper_<voice>.json; the script's words aligned to them (difflib)
       3 layout: place, set the fitted inserts' durations in sequence.json, re-run autocut, until nothing moves
       4 words.json (subtitle phrases, per-word times, film clock), cuts.json, mix.wav:
         voice + the takes' own audio (ducked) + score (edit/score/score.mp3, ducked; else the platform bed)
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import hconf
import os, re, sys, json, subprocess, difflib, urllib.request

slug = sys.argv[1]; arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
P = os.path.join(ROOT, "projects", slug); E = os.path.join(P, "edit"); VO = os.path.join(E, "vo")
S = json.load(open(os.path.join(VO, "script.json")))
PY = hconf.SONG_PY
SCORE = next((f for f in (os.path.join(E, "score", "score_cut.mp3"), os.path.join(E, "score", "score.mp3")) if os.path.exists(f)), "")  # score_cut = re-cut to a shorter edit
BED = SCORE if os.path.exists(SCORE) and not arg("--bed") else os.path.expanduser(arg("--bed", str(hconf.LOCAL / "brand" / "bed.mp3")))
key = hconf.secret("ELEVENLABS_API_KEY")
ISS = os.path.abspath(BED).startswith(os.path.join(E, "score"))  # a cut score keeps its own button ending
norm = lambda w: re.sub(r"[^a-z0-9]", "", w.lower())

def tts(voice_id, text, out):
    """v3 WITH TIMESTAMPS: the audio and the exact start/end of every character WE wrote (owner, 2026-12-04: whisper's word
    times drifted ~0.3-1 s on voice A, so cuts carried the previous sentence's tail: "the cut on voice is weird and got residues")."""
    req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}/with-timestamps?output_format=mp3_44100_128",
        data=json.dumps({"text": text, "model_id": "eleven_v3"}).encode(), headers={"xi-api-key": key, "Content-Type": "application/json"})
    j = json.loads(urllib.request.urlopen(req, timeout=300).read())
    import base64; open(out, "wb").write(base64.b64decode(j["audio_base64"]))
    al = j.get("normalized_alignment") if j.get("normalized_alignment") and "".join(j["normalized_alignment"]["characters"]) == text else j["alignment"]
    json.dump({"text": text, **al}, open(out.replace(".mp3", ".align.json"), "w"))

QC = r'''
import sys, json
from faster_whisper import WhisperModel
m = WhisperModel("small.en", device="cpu", compute_type="int8", cpu_threads=16)
for f in sys.argv[1:]: print(json.dumps(" ".join(s.text.strip() for s in m.transcribe(f, language="en", vad_filter=False)[0])))
'''

# 1-2: takes -> character alignment -> word times -> section cut points (take clock)
# A TAKE is a file whose align.json text is paragraphs ("\n\n"); a section uses the paragraph with its exact text. So an
# edited line can be voiced ALONE (--patch) and the rest of the old take kept: credit rule from the Tell digest (19 full
# retakes, ~11,900 chars for 739 shipped). --dry voices nothing: lengths from vo/lens.json (measured) or chars / the
# voice's measured rate, then prints the layout, spills and what a real run would bill.
import hashlib
DRY, PATCH = "--dry" in sys.argv, "--patch" in sys.argv
LENS_F = os.path.join(VO, "lens.json"); LENS = json.load(open(LENS_F)) if os.path.exists(LENS_F) else {}
paras = lambda f: json.load(open(f))["text"].split("\n\n") if os.path.exists(f) else []

def plan_voice(vname, secs):
    """which takes cover these sections: [(take.mp3, [texts]), ...] and what must be voiced [(take.mp3, text)]"""
    main = os.path.join(VO, f"take_{vname}.mp3"); have = paras(main.replace(".mp3", ".align.json"))
    full = "\n\n".join(x["text"] for x in secs)
    if arg("--retake") == vname or not have or (not PATCH and any(x["text"] not in have for x in secs)):
        return {main: [x["text"] for x in secs]}, [(main, full)]
    takes, todo = {main: have}, []
    for x in secs:
        if x["text"] in have: continue
        f = os.path.join(VO, f"take_{vname}_p{hashlib.md5(x['text'].encode()).hexdigest()[:8]}.mp3")
        takes[f] = [x["text"]]
        if paras(f.replace(".mp3", ".align.json")) != [x["text"]]: todo.append((f, x["text"]))
    return takes, todo

def cut_take(take, vname, lines):
    """cut points of every paragraph of one take -> {text: fields}"""
    AL = json.load(open(take.replace(".mp3", ".align.json"))); txt = AL["text"]
    ch, cs_, ce_ = AL["characters"], AL["character_start_times_seconds"], AL["character_end_times_seconds"]
    tempo = float(S.get("tempo", {}).get(vname, 1))   # pitch-safe pace (v3 reads slow and dramatic)
    if tempo != 1:
        tt = take.replace(".mp3", f"_x{tempo}.wav")
        if not os.path.exists(tt) or os.path.getmtime(tt) < os.path.getmtime(take):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", take, "-af", f"atempo={tempo}", "-ar", "48000", tt], check=True)
        take = tt
    sd = subprocess.run(["ffmpeg", "-hide_banner", "-i", take, "-af", "silencedetect=noise=-34dB:d=0.12", "-f", "null", "-"], capture_output=True, text=True).stderr
    SIL[take] = list(zip([float(v) for v in re.findall(r"silence_start: ([0-9.]+)", sd)], [float(v) for v in re.findall(r"silence_end: ([0-9.]+)", sd)]))
    secs = [{"text": t} for t in lines]
    # words of each paragraph from the character times (our own spelling, so subtitles read as written)
    pos, bounds = 0, []
    for x in secs:
        st = txt.index(x["text"], pos); en = st + len(x["text"]); pos = en; W = []
        for m in re.finditer(r"\S+", x["text"]):
            a0, b0 = st + m.start(), st + m.end() - 1
            W.append((m.group(), cs_[a0] / tempo, ce_[b0] / tempo))
        x["take"] = take; x["w"] = W; bounds.append((W[0][1], W[-1][2]))
    # BOUNDARIES SNAP TO THE REAL PAUSE, verified by ear (vo_snap.py)
    cut = {}; items = []
    for si in range(1, len(secs)):
        g = (bounds[si - 1][1] + bounds[si][0]) / 2
        items.append({"guess": g, "next": secs[si]["text"], "prev": secs[si - 1]["text"],
                      "cands": [q for q in SIL[take] if q[1] > g - 1.6 and q[0] < g + 1.6 and q[1] - q[0] >= .08]})
    if items:
        snap = json.loads(subprocess.run([PY, "-I", os.path.join(ROOT, "tools", "vo_snap.py")], input=json.dumps({"take": take, "items": items}),
                                         capture_output=True, text=True, check=True).stdout.strip().splitlines()[-1])
        for si, q in enumerate(snap, 1):
            if q: cut[si] = tuple(q)
        print(vname, os.path.basename(take), f"{len(cut)}/{len(secs) - 1} boundaries verified by ear")
    for si, x in enumerate(secs):
        w0, we = bounds[si]
        if si in cut: q = cut[si]; x["c0"] = round(max(q[1] - .1, (q[0] + q[1]) / 2), 3); sh = q[1] - w0 if abs(q[1] - w0) < 1.8 else 0
        else: x["c0"] = round(max(0, w0 - .08), 3); sh = 0
        if si + 1 in cut: q = cut[si + 1]; x["c1"] = round(min(q[0] + .15, (q[0] + q[1]) / 2), 3)
        elif si + 1 < len(secs):  # unverified boundary: the alignment, shifted like this line's words, stopping short of the next
            x["c1"] = round(min(we + sh + .22, bounds[si + 1][0] + sh - .05), 3)
        else:  # the take's last line ends where its trailing silence starts (the alignment's end drifts too)
            D = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", take]))
            tail = [q for q in SIL[take] if q[0] > x["c0"] + .3 and q[1] >= D - .05]
            x["c1"] = round(min(D, tail[-1][0] + .2) if tail else D, 3)
        if sh: x["w"] = [(w, a_ + sh, b_ + sh) for w, a_, b_ in x["w"]]
    return {x["text"]: x for x in secs}

SIL, BILL = {}, []
for vname, vid in S["voices"].items():
    secs = [x for x in S["sections"] if x.get("voice") == vname]
    if not secs: continue
    takes, todo = plan_voice(vname, secs)
    BILL += [(vname, f, t) for f, t in todo]
    if DRY:
        known = LENS.get(vname, {}); rate = (sum(len(t) for t in known) / sum(known.values())) if known else 14.0
        for x in secs:
            x["len"] = known.get(x["text"]) or round(len(x["text"]) / rate + .25, 3); x["est"] = x["text"] not in known
        continue
    if todo and "--over-cap" not in sys.argv and subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "ledger.py"), "voice", "--slug", slug,
                                                              "--check", "--chars", str(sum(len(t) for _, t in todo))]).returncode:
        sys.exit("voice cap: nothing voiced (try --dry --patch to see a smaller bill)")
    for f, t in todo:
        tts(vid, t, f); print("voiced", vname, os.path.basename(f), len(t), "chars")
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "ledger.py"), "voice", "--slug", slug, "--kind", "tts",
                        "--desc", f"{vname} {os.path.basename(f)}", "--chars", str(len(t))], check=False)
    got = {}
    for f, lines in takes.items(): got.update(cut_take(f, vname, lines))
    for x in secs:
        g = got[x["text"]]
        for k in ("take", "w", "c0", "c1"): x[k] = g[k]
        # only LONG pauses inside a line shrink (>maxgap, default 0.7 s), cut at the silence's middle, so no word is touched
        mg = x.get("maxgap", S.get("maxgap", 0.7)); segs, cs = [], x["c0"]
        for ss, se in SIL[x["take"]]:
            if ss > cs + .1 and se < x["c1"] - .1 and se - ss > mg: segs.append((cs, ss + .2)); cs = se - .2
        segs.append((cs, x["c1"])); x["segs"] = segs; x["len"] = round(sum(b - a for a, b in segs), 3)
    LENS[vname] = {x["text"]: x["len"] for x in secs}
if not DRY: json.dump(LENS, open(LENS_F, "w"), indent=1)
if BILL:
    print(("WOULD VOICE" if DRY else "voiced"), sum(len(t) for _, _, t in BILL), "chars:", ", ".join(f"{v} {len(t)}" for v, _, t in BILL))
    if DRY and not PATCH and any(os.path.basename(f) == f"take_{v}.mp3" for v, f, _ in BILL):
        print("  full retake; with --patch only the changed lines are voiced (run --dry --patch to see that bill)")

def tmap(x, tt):  # take time -> seconds into the (pause-trimmed) section
    acc = 0
    for a, b in x["segs"]:
        if tt <= b: return acc + max(0, tt - a)
        acc += b - a
    return acc

# 3: layout against the picture, inserts fitted to the read; autocut re-run until stable
SEQF = os.path.join(E, "sequence.json")
def autocut():
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "autocut.py"), slug, "--full"], check=True, capture_output=True)
    return json.load(open(os.path.join(E, "timeline.json")))
VOICED = [x for x in S["sections"] if x.get("voice")]
if any("shots" in x for x in S["sections"]):
    # VOICE-FIRST (owner, 2026-12-04: "the intercutting is off - redo it with all we got so intercutting + monologue feel
    # smooth"): every line carries its own picture plan. AI shots play at their natural length (trimmed only when the line is
    # shorter), coded inserts stretch to fill the rest, a silent line (his bet cards) is its shot with the card on it.
    # sequence.json is WRITTEN from the script; nothing is anchored to a cut made before the voice existed.
    LIB = S["shots_lib"]; gap = S.get("gap", .12); seq, t, pve, START = [], 0.0, -1.0, {}
    L_ = lambda r: (LIB[r]["to"] - LIB[r]["from"]) if "ins" not in LIB[r] else None
    for x in S["sections"]:
        START[x["id"]] = round(t, 3); shots = x["shots"]; ai = [r for r in shots if L_(r) is not None]; fl = [r for r in shots if L_(r) is None]
        ail = sum(L_(r) for r in ai)
        if x.get("voice"):
            vs = max(t + x.get("lead", .08), pve + gap); need = (vs - t) + x["len"] + x.get("tail", .15)
        else: vs, need = None, ail
        trim = {}
        if fl: fd = {r: (LIB[r].get("dur") or max(1.0, (need - ail) / len(fl))) for r in fl}
        else:
            fd = {}
            if x.get("voice") and ail > need + .05:   # the line is shorter than its shots: trim them (never under 0.6 s)
                k = need / ail; trim = {r: max(.6, L_(r) * k) for r in ai}
        D = 0
        for j_, r in enumerate(shots):
            it = dict(LIB[r]); line = x.get("cards", {}).get(r) or (x.get("silent", "") if j_ == 0 else "")   # his bet cards ride their own shot
            if r in fd: it = {"ins": it["ins"], "dur": round(fd[r], 2), "line": line}; D += fd[r]
            else:
                if r in trim: it["to"] = round(it["from"] + trim[r], 2)
                it["line"] = line; D += it["to"] - it["from"]
            seq.append(it)
        if x.get("voice"): x["at"] = round(vs, 3); pve = vs + x["len"]
        x["pic"] = (round(t, 2), round(t + D, 2)); t += D
    if DRY:   # no files written: the layout as it WOULD land, est = length guessed from the voice's measured rate
        print("DRY layout; film", round(t, 2), "s (no audio, no files written)")
        for x in S["sections"]:
            a_, b_ = x["pic"]
            if x.get("voice"):
                sp = x["at"] + x["len"] - b_
                print(f'{x["id"]:4} pic {a_:6.2f}-{b_:6.2f} voice {x["at"]:6.2f}-{x["at"] + x["len"]:6.2f}' + (" est" if x.get("est") else "    ")
                      + (f"  spills {sp:.2f}s into next" if sp > .25 else ""))
            else: print(f'{x["id"]:4} pic {a_:6.2f}-{b_:6.2f} (silent)')
        AD = [(a, b) for a, b in zip([r for x in S["sections"] for r in x["shots"]], [r for x in S["sections"] for r in x["shots"]][1:])
              if "ins" in LIB[a] and "ins" in LIB[b]]
        if AD: print("ADJACENT CODED INSERTS (weave-film rule):", AD)
        sys.exit(0)
    json.dump(seq, open(SEQF, "w")); T = autocut()
    json.dump(START, open(os.path.join(VO, "sections.json"), "w"))
    print("voice-first layout; film", T["total"], "s")
    for x in S["sections"]:
        a_, b_ = x["pic"]
        if x.get("voice"):
            sp = x["at"] + x["len"] - b_
            print(f'{x["id"]:4} pic {a_:6.2f}-{b_:6.2f} voice {x["at"]:6.2f}-{x["at"] + x["len"]:6.2f}' + (f"  spills {sp:.2f}s into next" if sp > .25 else ""))
        else: print(f'{x["id"]:4} pic {a_:6.2f}-{b_:6.2f} (silent: {x.get("silent", "")})')
else:
  for it in range(6):
    T = autocut(); C = {c["n"]: c for c in T["clips"]}; end = -1; changed = False
    seq = json.load(open(SEQF))
    for x in VOICED:
        x["at"] = round(max(C[x["anchor"]]["a"] + x.get("off", 0), end + S.get("gap", .2)), 3); end = x["at"] + x["len"]
        if x.get("fit"):
            want = round(end + S.get("fitpad", .4) - C[x["fit"]]["a"], 2)
            for s_ in seq:
                if str(s_.get("ins")) == x["fit"] and abs(s_.get("dur", 0) - want) > .02: s_["dur"] = want; changed = True
    if not changed: break
    json.dump(seq, open(SEQF, "w"))
  print("layout settled after", it + 1, "pass(es); film", T["total"], "s")

# 4: subtitles: phrases break at . ? ! (or , : after 3 words, or 6 words)
phrases = []
for x in VOICED:
    cur = []
    for j, (w, s0, e0) in enumerate(x["w"]):
        cur.append({"w": w, "t": round(x["at"] + tmap(x, s0), 3), "e": round(x["at"] + tmap(x, e0), 3)})
        if re.search(r"[.?!]$", w) or (re.search(r"[,:]$", w) and len(cur) >= 3) or len(cur) >= 6 or len(" ".join(c["w"] for c in cur)) >= 24 or j == len(x["w"]) - 1:
            phrases.append({"voice": x["voice"], "sec": x["id"], "start": round(cur[0]["t"] - .06, 3), "end": round(cur[-1]["e"] + .45, 3), "words": cur}); cur = []
phrases.sort(key=lambda p: p["start"])
for i in range(len(phrases) - 1): phrases[i]["end"] = round(min(phrases[i]["end"], phrases[i + 1]["start"] - .02), 3)
json.dump(phrases, open(os.path.join(VO, "words.json"), "w"), indent=0)
json.dump([{k: x.get(k) for k in ("id", "voice", "at", "c0", "c1", "anchor")} for x in VOICED], open(os.path.join(VO, "cuts.json"), "w"), indent=1)

# mix: voice; the takes' own sound (the clip audio = chips, felt, room) ducked under the voice; the score ducked too
total = T["total"]; ins, f, n = [], [], 0
for x in VOICED:
    acc = 0
    for a, b in x["segs"]:
        ins += ["-i", x["take"]]; ms = int((x["at"] + acc) * 1000); acc += b - a
        f.append(f'[{n}:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.04,afade=t=out:st={b - a - .1:.3f}:d=0.1,adelay={ms}|{ms}[v{n}]'); n += 1
nv = n; fx = []
for c in T["clips"]:
    if c["kind"] != "take" or not c.get("src"): continue
    src = os.path.join(E, "hf", c["src"])
    if not os.path.exists(src) or not subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", src], capture_output=True, text=True).stdout.strip(): continue
    ins += ["-i", src]; ms = int(c["a"] * 1000); u = c["use"] or (c["b"] - c["a"])
    f.append(f'[{n}:a]atrim={c["ms"]}:{c["ms"] + u},asetpts=PTS-STARTPTS,afade=t=in:d=0.12,afade=t=out:st={max(0, u - .15):.3f}:d=0.15,adelay={ms}|{ms}[x{n}]'); fx.append(f"x{n}"); n += 1
ins += (["-i", BED] if ISS else ["-stream_loop", "-1", "-i", BED]); nb = n
f.append("".join(f"[v{i}]" for i in range(nv)) + f"amix=inputs={nv}:normalize=0,apad[vo];[vo]asplit=3[vo1][vo2][vo3]")
f.append(f'[{nb}:a]volume={arg("--music-gain", "0.30")},afade=t=in:d=0.8{"" if ISS else f",afade=t=out:st={total - 1.2}:d=1.2"}[b0];[b0][vo1]sidechaincompress=threshold=0.04:ratio=5:attack=25:release=450[mus]')
if fx:
    f.append("".join(f"[{k}]" for k in fx) + f'amix=inputs={len(fx)}:normalize=0,volume={arg("--sfx-gain", "0.55")},apad[fx0];[fx0][vo2]sidechaincompress=threshold=0.04:ratio=4:attack=15:release=300[sfx]')
    f.append(f"[mus][sfx][vo3]amix=inputs=3:normalize=0,atrim=0:{total},loudnorm=I=-14:TP=-1.5:LRA=11[out]")
else:
    f.append(f"[mus][vo3]amix=inputs=2:normalize=0,atrim=0:{total},loudnorm=I=-14:TP=-1.5:LRA=11[out]")
r = subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(f), "-map", "[out]", "-ar", "48000", "-c:a", "pcm_s16le", os.path.join(VO, "mix.wav")], capture_output=True, text=True)
if r.returncode: sys.exit(r.stderr[-800:])
autocut()  # the composition picks up words.json + mix.wav
# QC: whisper LISTENS to every cut and says what it hears; a cut that carries a neighbour's words is flagged
os.makedirs("/tmp/vo_qc", exist_ok=True); fs = []
for x in VOICED:
    f_ = f"/tmp/vo_qc/{x['id']}.wav"; fs.append(f_)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", x["take"], "-ss", str(x["c0"]), "-to", str(x["c1"]), f_], check=True)
open("/tmp/vo_qc.py", "w").write(QC)
heard = [json.loads(l) for l in subprocess.run([PY, "-I", "/tmp/vo_qc.py", *fs], capture_output=True, text=True).stdout.strip().splitlines()]
for x, h in zip(VOICED, heard):
    want = [norm(w) for w in x["text"].split()]; got = [norm(w) for w in h.split()]
    extra = len(got) > len(want) + 1 or (got and want and got[0] != want[0] and not want[0].startswith(got[0][:2]) and not got[0][:1].isdigit())
    print(f'QC {x["id"]:4} {"!! " if extra else "ok "}heard: {h}')
print(f"mix.wav {total} s · {len(phrases)} subtitle phrases · {len(fx)} clip sounds · music {os.path.basename(BED)}")
