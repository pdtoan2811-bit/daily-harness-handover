#!/usr/bin/env python3
"""autocut.py - cut generated takes to the brief's shot timing and assemble the whole short in Hyperframes. Free, local.

  python3 -I tools/autocut.py SLUG            -> projects/SLUG/edit/hf/index.html (+ media/, cuts.json), then preview it with
  python3 -I tools/studio.py SLUG     (the default: Studio with comment mode, comments come back to the chat)

Why: Seedance does not keep sub-2 s cut times (take A: planned 1.5/3.0/4.5, got 2.50/3.71/4.96). So the brief's rhythm is
restored in the edit, the way film is cut: generate with handles, trim each shot here.
How, per AI group (A, B, C = rows of the brief with that grp):
  1. newest take takes/<G>-*-t<n>.mp4; real cuts measured with ffmpeg scdet (threshold 8);
  2. segments map to the group's shots in order (count mismatch is reported in cuts.json);
  3. inside each segment the planned-length window with the MOST motion is kept (cut on action), 0.08 s away from cuts;
     a segment shorter than planned uses takes/fix/shot_<n>.mp4 (Wan 3.0 re-gen, tools/stretch.py) if present, else plays its real footage only and the rest of the cut moves up (no frozen holds, owner, 2026-12-04);
  4. a shot with no take yet shows its storyboard panel (storyboard/sheet-N.png, from prompts/storyboard.md's Panel map).
Real inserts (grp I) come from the capture crops listed in projects/SLUG/edit/inserts.json. Lines show as draft captions."""
import os, re, sys, json, glob, subprocess, shutil
HERE_ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import say, hconf
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); ROOT = os.path.join(HERE, "..")
slug = sys.argv[1]; P = os.path.join(ROOT, "projects", slug)
OUT = os.path.join(P, "edit", sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else "hf"); M = os.path.join(OUT, "media")   # --out hf_x: a second review build beside the main one
ADDCUT = {}   # --addcut A@12.44 [B@3.1]: a hard cut the detector missed (2026-12-07, take A v2 shot 4->5 at 12.44 s)
for _x in sys.argv:
    if re.match(r"^[A-Z]@[0-9.]+$", _x): ADDCUT.setdefault(_x[0], []).append(float(_x[2:]))
PICK = dict(a.split("=", 1) for a in sys.argv if re.match(r"^[A-Z]=\S+$", a)) if any(x == "--take" for x in sys.argv) else {}   # --take A=A-r3-vref-t1: review that take instead of the newest
os.makedirs(M, exist_ok=True)
T = os.path.join(ROOT, "templates", "daily-short")
for f in ("hyperframes.json", "package.json", "meta.json"): shutil.copy(os.path.join(T, f), OUT)
shutil.copytree(os.path.join(T, "fonts"), os.path.join(OUT, "fonts"), dirs_exist_ok=True)
rows = json.loads(subprocess.run([sys.executable, "-I", os.path.join(HERE, "shotcheck.py"), slug, "--json"], capture_output=True, text=True).stdout)["rows"]
dur_total = rows[-1]["b"]

def cuts(v):
    r = subprocess.run(["ffmpeg", "-i", v, "-vf", "scdet=threshold=8", "-f", "null", "-"], capture_output=True, text=True)
    c = [float(x) for x in re.findall(r"lavfi\.scd\.time: ([0-9.]+)", r.stderr)]
    base = re.sub(r"(-fix\d+)?\.mp4$", "", v); sj = base + ".scenes.json"
    if re.search(r"-fix\d+\.mp4$", v) and os.path.exists(sj):   # a Wan splice keeps the timing but softens the cut scdet
        fx = os.path.join(os.path.dirname(v), "fix", os.path.basename(base))   # needs: add back the edges of every scene
        for s in json.load(open(sj))["scenes"]:                         # that was actually replaced (takes/fix/<take>_s<n>.mp4)
            if os.path.exists(f"{fx}_s{s['scene']}.mp4"): c += [s["a"], s["b"]]
        c = sorted(c)
    # no shot is shorter than 0.4 s: a flash at the very start (C-r3-t2 0.04 s) or a Wan splice seam (A-fix1 8.88 + 8.92)
    # is not a shot change; mapping it gave shots 2 and 14 negative length in the first real cut (2026-12-05)
    out, L = [], length(v)
    for x in c:
        if x < 0.6 or L - x < 0.4 or (out and x - out[-1] < 0.4): continue
        out.append(x)
    return out
def LJ(take_path):
    """lines.json of THIS take version if transcribed, else of its base take (a pickup splice shifts the timing)."""
    own = re.sub(r"\.mp4$", "", take_path) + ".lines.json"
    return own if os.path.exists(own) else re.sub(r"(-fix\d+)?\.mp4$", "", take_path) + ".lines.json"
def length(v):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", v], capture_output=True, text=True).stdout)
def motion(v, fps=12):
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", v, "-vf", f"fps={fps},scale=64:114,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, 114, 64).astype(np.int16)
    d = np.abs(np.diff(a, axis=0)).mean(axis=(1, 2)); return [0.0] + list(d), fps
def best_window(mot, fps, s, e, d, req=None, L=None):
    """The kept window of a shot (self-audit 2026-12-05, the owner "weird"): it ENDS on the shot's end state (the prompt's
    END STATE is what the shot was made for; motion-picking ended the film mid-tilt), and it holds every line whose
    middle falls in the shot, inside the shot's own cuts (motion-picking had cut the "A" off "A guess")."""
    lo, hi = s + 0.08, e - 0.08
    if req:
        rs, re_ = req[0] - 0.2, req[1] + 0.3
        lo = max(s + 0.04, min(lo, rs)); hi = min(e - 0.04, max(hi, re_))   # never past the shot's own cuts (a leak = a flash of the next shot)
        st = max(lo, min(hi - d, rs)); return st, max(min(d, hi - st), min(hi, re_) - st)
    if hi - lo <= d: return lo, hi - lo
    return hi - d, d

# storyboard panel map: brief shot -> (sheet, panel index, panels on sheet)
sb = open(os.path.join(P, "prompts", "storyboard.md"), encoding="utf-8").read() if os.path.exists(os.path.join(P, "prompts", "storyboard.md")) else ""
pan = {}
for m in re.finditer(r"^\|\s*(\d+)\s*\|[^\n]*\|\s*(\d+)\s*\|\s*$", sb, re.M): pan.setdefault(int(m.group(2)), []).append(int(m.group(1)))
def panel_png(n):
    from PIL import Image
    for sh, ns in pan.items():
        if n in ns:
            f = glob.glob(os.path.join(P, "storyboard", f"sheet-{sh}.png"))
            if not f: return None
            im = Image.open(f[0]); w, h = im.size; k = ns.index(n); pw = w / len(ns)
            out = os.path.join(M, f"sb_{n}.png"); im.crop((int(k * pw), int(h * 0.1), int((k + 1) * pw), h)).save(out); return f"media/sb_{n}.png"
    return None

report, clips = {}, []
groups = sorted({r["g"] for r in rows if r["g"] != "I"})
for g in groups:
    shots = [r for r in rows if r["g"] == g]
    takes = sorted(glob.glob(os.path.join(P, "takes", f"{g}-*-t*.mp4")), key=os.path.getmtime)
    if not takes:
        for r in shots: clips.append(dict(r, kind="board", src=panel_png(r["n"])))
        report[g] = {"take": None}; continue
    v = os.path.join(P, "takes", PICK[g] + ".mp4") if g in PICK else takes[-1]; L = length(v); c = sorted(set(cuts(v) + ADDCUT.get(g, []))); seg = list(zip([0.0] + c, c + [L])); mot, fps = motion(v)
    # consecutive shots on the SAME camera id show no visible cut: when segments are fewer than shots, split such a
    # segment between them in proportion to their planned lengths (camera ids from the '— SHOT n —' lines of g_<G>.md)
    gp = os.path.join(P, "prompts", f"g_{g}.md")
    cams = [ (re.findall(r"\b([A-Z]+-C\d+)\b", l) or [None])[0] for l in open(gp, encoding="utf-8").read().splitlines() if re.search(r"— SHOT \d+ —", l)] if os.path.exists(gp) else []
    if len(seg) < len(shots) and len(cams) == len(shots):
        new, i, k = [], 0, 0
        while i < len(shots) and k < len(seg):
            j = i
            while j + 1 < len(shots) and cams[j + 1] == cams[i] and (len(seg) - k) < (len(shots) - j): j += 1
            s0, e0 = seg[k]; tot = sum(shots[x]["b"] - shots[x]["a"] for x in range(i, j + 1)); t = s0
            for x in range(i, j + 1):
                w = (e0 - s0) * (shots[x]["b"] - shots[x]["a"]) / tot; new.append((t, t + w)); t += w
            i, k = j + 1, k + 1
        seg = new
    # a keyframe every 0.5 s (owner, 2026-12-07 "preview lag and stutter"): each shot is its own <video> that loads and
    # seeks cold at its cut; MAGI/Seedance files carry a keyframe every 3-5 s, so every cut decoded seconds of video first
    _dst = os.path.join(M, f"take_{g}.mp4")
    if subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", v, "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-g", "12", "-keyint_min", "12",
                       "-sc_threshold", "0", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", _dst]).returncode: shutil.copy(v, _dst)
    rep = {"take": os.path.basename(v), "length": round(L, 2), "cuts": [round(x, 2) for x in c], "planned": len(shots), "found": len(seg), "shots": []}
    for i, r in enumerate(shots):
        d = r["b"] - r["a"]
        if i >= len(seg):
            clips.append(dict(r, kind="board", src=panel_png(r["n"]))); rep["shots"].append({"n": r["n"], "status": "no segment, storyboard shown"}); continue
        s, e = seg[i]
        _lj = LJ(v)   # heard line times (transcribe.py)
        _hl = [x for x in (json.load(open(_lj)) if os.path.exists(_lj) else []) if s <= (x["start"] + x["end"]) / 2 < e]
        st, use = best_window(mot, fps, s, e, d, (min(x["start"] for x in _hl), max(x["end"] for x in _hl)) if _hl else None, L)
        if r["n"] == max(x["n"] for x in rows if x["g"] != "I"):   # the film's LAST live-action shot plays its whole segment,
            st, use = s + 0.04, (e - 0.04) - (s + 0.04)              # to the end of the take (the owner 1:00.6 "cut too soon")
        fx = os.path.join(P, "takes", "fix", f"shot_{r['n']}.mp4")
        rd = os.path.join(P, "takes", "fix", f"shot_{r['n']}_redo.mp4")  # a re-made shot whose CONTENT was wrong: play it whole, ripple the rest
        if os.path.exists(rd):
            rl = length(rd); shutil.copy(rd, os.path.join(M, f"redo_{r['n']}.mp4"))
            clips.append(dict(r, kind="take", src=f"media/redo_{r['n']}.mp4", ms=0.05, use=round(rl - 0.1, 3), hold=None, redo=True))
            rep["shots"].append({"n": r["n"], "redo": os.path.basename(rd), "length": round(rl, 2)}); continue
        if use < d - 0.05 and os.path.exists(fx):  # Wan 3.0 re-gen of a short shot (tools/stretch.py): trim the planned length from it
            fl = length(fx); fm, ff = motion(fx); fst, fuse = best_window(fm, ff, 0.0, fl, d)
            shutil.copy(fx, os.path.join(M, f"fix_{r['n']}.mp4"))
            clips.append(dict(r, kind="take", src=f"media/fix_{r['n']}.mp4", ms=round(fst, 3), use=round(fuse, 3), hold=None))
            rep["shots"].append({"n": r["n"], "segment": [round(s, 2), round(e, 2)], "short_by": round(max(0, d - use), 2), "fixed_with": "wan3_0", "kept_from_fix": [round(fst, 2), round(fst + fuse, 2)]})
            continue
        hold = None
        if use < d - 0.02:
            hold = f"media/hold_{r['n']}.png"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{s + use - 0.05:.3f}", "-i", v, "-frames:v", "1", os.path.join(OUT, hold)])
        clips.append(dict(r, kind="take", src=f"media/take_{g}.mp4", ms=round(st, 3), use=round(use, 3), hold=hold))
        rep["shots"].append({"n": r["n"], "segment": [round(s, 2), round(e, 2)], "kept": [round(st, 2), round(st + use, 2)], "planned": d, "short_by": round(max(0, d - use), 2)})
    report[g] = rep

ins = json.load(open(os.path.join(P, "edit", "inserts.json")))
from PIL import Image
for r in rows:
    if r["g"] != "I": continue
    spec = ins.get(str(r["n"]))
    if spec and spec.get("v2"):   # inserts v2 (owner, 2026-12-06: lens + lifted parts) as LIVE code in this composition,
        clips.append(dict(r, kind="insert", src=None, v2=True, label=spec.get("label", "real read")))   # never a baked video
    elif spec and spec.get("video"):   # a rendered insert clip, played whole
        shutil.copy(os.path.join(P, spec["video"]), os.path.join(M, f"ins_{r['n']}.mp4"))
        clips.append(dict(r, kind="insert", src=f"media/ins_{r['n']}.mp4", video=True, label=spec.get("label", "real read")))
    elif spec and spec.get("file"):
        im = Image.open(os.path.expanduser(spec["file"])); k = spec.get("scale", 2)
        if spec.get("box"):
            x, y, w, h = spec["box"]; pad = spec.get("pad", 40)
            im = im.crop((max(0, (x - pad) * k), max(0, (y - pad) * k), (x + w + pad) * k, (y + h + pad) * k))
        im.save(os.path.join(M, f"ins_{r['n']}.png")); clips.append(dict(r, kind="insert", src=f"media/ins_{r['n']}.png", label=spec.get("label", "real read")))
    else:
        clips.append(dict(r, kind="end" if spec and spec.get("end") else "insert", src=None, label=(spec or {}).get("label", "")))
clips.sort(key=lambda x: x["a"])
FULL = "--full" in sys.argv  # owner, 2026-12-04 "you are cutting the footage too, make it prompt only, let me view full":
if FULL:                     # every take plays WHOLE, uncut, in story order; captions keep their prompt-timeline offsets
    seq, t, seen = [], 0.0, set()
    for x in clips:
        g = x.get("g")
        if x["kind"] == "take" and g in report and report[g].get("take"):
            if g in seen: continue
            seen.add(g); L = report[g]["length"]; g0 = min(r["a"] for r in rows if r["g"] == g)
            seq.append(dict(n=g, a=t, b=t + L, kind="take", src=f"media/take_{g}.mp4", ms=0, use=L, hold=None, line=""))
            _b = os.path.join(P, "takes", re.sub(r"(-fix\d+)?\.mp4$", "", str(report[g]["take"])))
            wf = _b + ".lines.json" if os.path.exists(_b + ".lines.json") else _b + ".words.json"   # script text at heard time first
            if os.path.exists(wf):   # captions at the voice's REAL time (tools/transcribe.py): Seedance stretches takes 1-3 s
                for k, ph in enumerate(json.load(open(wf))):
                    seq.append(dict(n=f"w{g}{k}", a=round(t + ph["start"], 3), b=round(t + min(ph["end"] + .4, L), 3), kind="caponly", line=say.caption(ph["text"])))
            o = 0.0  # prompt-timeline offset: the group's shots run back to back in the take even when the story spreads them
            for r in ([] if os.path.exists(wf) else rows):   # (take T = shots 4 + 15: story time put shot 15's caption 20 s past the take)
                if r["g"] != g: continue
                if (r.get("line") or "").strip().strip(chr(34)).strip() and o < L:
                    seq.append(dict(n=f"c{r['n']}", a=round(t + o, 3), b=round(t + min(o + r["b"] - r["a"], L), 3), kind="caponly", line=r["line"]))
                o += r["b"] - r["a"]
            t += L
            for r in rows:  # a redo take for a shot of this group plays whole right after the group's take
                rd = os.path.join(P, "takes", "fix", f"shot_{r['n']}_redo.mp4")
                if r["g"] == g and os.path.exists(rd):
                    rl = length(rd); shutil.copy(rd, os.path.join(M, f"redo_{r['n']}.mp4"))
                    seq.append(dict(n=f"r{r['n']}", a=t, b=t + rl, kind="take", src=f"media/redo_{r['n']}.mp4", ms=0, use=rl, hold=None, line="")); t += rl
        else:
            d = x["b"] - x["a"]; seq.append(dict(x, a=round(t, 3), b=round(t + d, 3))); t += d
    clips = seq; dur_total = round(t, 3)
SEQ = os.path.join(P, "edit", "sequence.json")  # an explicit running order (the owner re-orders the ending): only whole shots between
if FULL and os.path.exists(SEQ):                # Seedance's own cuts, never a trim inside a shot. Items:
    # {"take":"C","from":0,"to":7.54} prompt captions of the group fall inside the range · {"src":"takes/x.mp4","from":0,"to":3.2,"line":".."}
    # {"ins":22,"line":".."} a real insert / end card from the brief (line overrides its caption)
    base = {x["n"]: x for x in clips if x["kind"] in ("insert", "end")}
    seq, t = [], 0.0
    for k, it in enumerate(json.load(open(SEQ))):
        if "ins" in it:
            x = base[it["ins"]]; d = it.get("dur", x["b"] - x["a"])
            seq.append(dict(x, a=round(t, 3), b=round(t + d, 3), line=it.get("line", x.get("line")))); t += d; continue
        if "take" in it:
            g = it["take"]; src = f"media/take_{g}.mp4"; L = report[g]["length"]
        else:
            g = None; src = f"media/seq_{k}.mp4"; shutil.copy(os.path.join(P, it["src"]), os.path.join(M, f"seq_{k}.mp4")); L = length(os.path.join(P, it["src"]))
        f0, f1 = it.get("from", 0), min(it.get("to", L), L); d = f1 - f0
        seq.append(dict(n=f"s{k}", a=round(t, 3), b=round(t + d, 3), kind="take", src=src, ms=f0, use=round(d, 3), hold=None, line=""))
        if g and "line" not in it:   # a take RANGE with its own "line" (even "") carries that caption, not the prompt's
            g0 = min(r["a"] for r in rows if r["g"] == g)
            for r in rows:
                o = r["a"] - g0
                if r["g"] == g and f0 <= o < f1 and (r.get("line") or "").strip().strip(chr(34)).strip():
                    seq.append(dict(n=f"c{r['n']}", a=round(t + o - f0, 3), b=round(t + min(r["b"] - g0, f1) - f0, 3), kind="caponly", line=r["line"]))
        elif it.get("line"):
            seq.append(dict(n=f"c{k}", a=round(t, 3), b=round(t + d, 3), kind="caponly", line=it["line"]))
        t += d
    clips = seq; dur_total = round(t, 3)
# NO STILL FRAMES (the owner Studio note 2026-12-04 "remove all still images, I'm happy with the cut"): a short shot plays
# only its real footage and everything after it moves up (ripple); no frozen last-frame holds. Wan fixes still win if present.
shift = 0.0
for x in ([] if FULL else clips):
    x["a"] = round(x["a"] - shift, 3); x["b"] = round(x["b"] - shift, 3)
    # a take shot plays exactly its kept window: shorter (no still hold) OR LONGER (a window grown to hold its spoken
    # line, self-audit 2026-12-05: the lawyer's shot ran under the owner's) - everything after it ripples by the difference
    if x["kind"] == "take" and abs((x["b"] - x["a"]) - x["use"]) > 0.005:
        gap = (x["b"] - x["a"]) - x["use"]; x["b"] = round(x["a"] + x["use"], 3); x["hold"] = None; shift += gap
dur_total = round(dur_total - shift, 3)
# CUTAWAYS (the owner Studio 2026-12-05 0:38.3 "dont cut the video here - choose somewhere else since you cut is not clean
# without audio"): an insert can sit ON TOP of a running take instead of taking its own slot, so the take's sound never
# stops. edit/cutaways.json {"17": {"take": "C", "at": 8.0, "to": 9.85, "join": [16, 18]}}: insert 17 shows while take C
# plays its own seconds 8.0-9.85 (pick a PAUSE: no word may be cut at either edge); "join" makes those two shots of the
# same take continuous (the second starts where the first ends), so no word is cut where the insert used to be.
CA = os.path.join(P, "edit", "cutaways.json")
OVER = set()
if not FULL and os.path.exists(CA):
    byn = {str(x["n"]): x for x in clips}
    for n_, c_ in json.load(open(CA)).items():
        if n_.startswith("_") or n_ not in byn: continue
        x = byn[n_]; d_ = x["b"] - x["a"]
        for y in clips:   # the insert leaves its slot: everything after it moves up
            if y["a"] >= x["b"] - 1e-6: y["a"] = round(y["a"] - d_, 3); y["b"] = round(y["b"] - d_, 3)
        dur_total = round(dur_total - d_, 3)
        if c_.get("join"):
            p_, q_ = byn[str(c_["join"][0])], byn[str(c_["join"][1])]
            if p_.get("src") == q_.get("src"):
                e_ = round(float(p_["ms"]) + float(p_["use"]), 3); grow = round(float(q_["ms"]) - e_, 3)
                q_["ms"] = e_; q_["use"] = round(float(q_["use"]) + grow, 3)
                for y in clips:
                    if y is q_: y["b"] = round(y["b"] + grow, 3)
                    elif y["a"] >= q_["a"] + 1e-6 and y is not x: y["a"] = round(y["a"] + grow, 3); y["b"] = round(y["b"] + grow, 3)
                dur_total = round(dur_total + grow, 3)
        src_ = f"media/take_{c_['take']}.mp4"
        def film_t(t):
            for y in clips:
                if y.get("src") == src_ and y["kind"] == "take" and float(y["ms"]) - 1e-3 <= t <= float(y["ms"]) + float(y["use"]) + 1e-3:
                    return y["a"] + (t - float(y["ms"]))
            have = ", ".join(f"{float(y['ms']):.2f}-{float(y['ms']) + float(y['use']):.2f}" for y in clips if y.get("src") == src_ and y["kind"] == "take")
            sys.exit(f"cutaway {n_}: take {c_['take']} second {t} is not in the cut (take {c_['take']} seconds in the cut: {have})")
        x["a"], x["b"] = round(film_t(c_["at"]), 3), round(film_t(c_["to"]), 3); OVER.add(str(n_))
        print(f"cutaway: insert {n_} over take {c_['take']} {c_['at']}-{c_['to']} s -> film {x['a']}-{x['b']}")
    clips.sort(key=lambda x: x["a"])
    _eh = json.load(open(CA)).get("_end_hold")   # owner, 2026-12-07: the kinetic end card needs ~4 s, the brief row gives 2.8 and shotcheck (avg shot <= 2.5 s) must not be relaxed:
    if _eh and clips:                             # hold the LAST clip (the end card) this many seconds longer in the cut only
        clips[-1]["b"] = round(clips[-1]["b"] + float(_eh), 3); dur_total = round(dur_total + float(_eh), 3); print(f"end hold: +{_eh} s -> {dur_total} s")
# the film's clock for the sound (tools/vo_take.py): where every take sits, so its own audio (chips, room) plays under the voice
if True: json.dump({"total": dur_total, "mode": "full" if FULL else "cut", "clips": [dict(n=str(x["n"]), kind=x["kind"], a=x["a"], b=x["b"], src=x.get("src"), ms=x.get("ms", 0), use=x.get("use"))
                    for x in clips if x["kind"] != "caponly"]}, open(os.path.join(P, "edit", "timeline.json"), "w"), indent=0)
json.dump(report, open(os.path.join(P, "edit", "cuts.json"), "w"), indent=1)


def spoken_text(cell):
    """Caption text from a brief line cell: voice tags (TAKE/VO/SYNC who[@n]:) stripped, CARD text kept, (sound) cues and "" dropped
    (owner, 2026-12-05 Studio: subtitles showed 'TAKE mira: ...' and '(the lamp hums)')."""
    out = []
    for part in cell.split(" · "):
        p = part.strip()
        if not p or p == '""' or (p.startswith("(") and p.endswith(")")): continue
        p = re.sub(r"^(TAKE|VO|SYNC|EAR)\s+[\w-]+(@\d+)?\s*:\s*", "", p); p = re.sub(r"^CARD\s*:\s*", "", p)
        out.append(p.strip().strip(chr(34)).strip())
    return " ".join(x for x in out if x)

H, J = [], []
CUTCAP = bool(re.search(r"^## DIALOGUE", open(os.path.join(P, "story.md"), encoding="utf-8").read(), re.M)) if os.path.exists(os.path.join(P, "story.md")) else False
VOXF = os.path.join(P, "edit", "vo", "words.json"); VOX = json.load(open(VOXF)) if FULL and os.path.exists(VOXF) else []
RS = False
STEMS = "--onemix" not in sys.argv   # cut mode: one <audio> per take clip + the music on its own track (see below)
_AJ = os.path.join(P, "edit", "audio.json"); _A = json.load(open(_AJ)) if os.path.exists(_AJ) else {}
AUDIO_VOL = {k: v for k, v in _A.items() if not k.startswith("_") and k != "music_lufs"}   # per-clip dB trims; "music": volume 0-1
MUSIC_LUFS = _A.get("music_lufs", -27)
MOVES = json.load(open(os.path.join(P, "edit", "moves.json"))) if os.path.exists(os.path.join(P, "edit", "moves.json")) else {}
# a re-made take keeps its media name (take_D.mp4): the Studio browser kept playing the OLD file from cache and the owner saw
# "nothing changed" (2026-12-05). Every media src carries ?v=<mtime>.
def BUST(src):
    f = os.path.join(OUT, src) if src else ""
    return f"?v={int(os.path.getmtime(f))}" if f and os.path.exists(f) else ""
SILENT = set(json.load(open(os.path.join(P, "edit", "voices.json"))).get("silent", [])) if os.path.exists(os.path.join(P, "edit", "voices.json")) else set()
for x in clips:
    a, d, n = x["a"], x["b"] - x["a"], x["n"]
    if x["kind"] == "caponly": pass
    elif x["kind"] == "take":
        H.append(f'<video id="v{n}" class="clip fill" data-start="{a}" data-duration="{x["use"]:.3f}" data-media-start="{x["ms"]}" data-track-index="0" src="{x["src"]}{BUST(x["src"])}" muted playsinline></video>')
        # CAMERA in the edit (edit/moves.json, owner, 2026-12-05 "use hyperframe to fix not re gen"): punch-ins, pushes,
        # a dutch tilt on a take shot, free. {"23": {"origin": "50% 46%", "steps": [{"at": 0, "scale": 1, "rot": -1.5},
        # {"at": .44, "scale": 1.32}  (no "dur" = a hard punch, reads as a cut-in), {"at": .5, "dur": 1.6, "scale": 1.42}]}}
        # "at" is seconds into the shot; x/y in px of the 1080x1920 frame. Draft takes are 480p: keep scale <= 1.7.
        mv = MOVES.get(str(n))
        if mv:
            J.append(f'tl.set("#v{n}",{{transformOrigin:"{mv.get("origin", "50% 50%")}"}},{a:.3f});')
            for s_ in mv["steps"]:
                props = ",".join(f'{ {"rot": "rotation"}.get(k, k)}:{v}' for k, v in s_.items() if k in ("scale", "x", "y", "rot"))
                if s_.get("dur"): J.append(f'tl.to("#v{n}",{{{props},duration:{s_["dur"]},ease:"{s_.get("ease", "sine.inOut")}"}},{a + s_["at"]:.3f});')
                else: J.append(f'tl.set("#v{n}",{{{props}}},{a + s_["at"]:.3f});')
        if x["hold"]: H.append(f'<img id="h{n}" class="clip fill" data-start="{a + x["use"]:.3f}" data-duration="{d - x["use"]:.3f}" data-track-index="1" src="{x["hold"]}">')
    elif x["kind"] == "board":
        img = f'<img class="sbimg" src="{x["src"]}">' if x["src"] else ""
        H.append(f'<div id="b{n}" class="clip board" data-start="{a}" data-duration="{d}" data-track-index="0">{img}<div class="btag mono">storyboard · shot {n} · not generated yet</div></div>')
    elif x["kind"] == "insert" and x.get("v2") and not os.path.exists(os.path.join(P, "edit", "inserts_v2", "build.py")):
        # inserts not built yet (takes review comes before the insert build): show a stand-in, don't crash (2026-12-06)
        H.append(f'<div id="b{n}" class="clip board" data-start="{a}" data-duration="{d}" data-track-index="0"><div class="btag mono">real insert · shot {n} · built at the edit stage</div></div>')
    elif x["kind"] == "insert" and x.get("v2"):
        import importlib.util as _iu
        if "V2" not in globals():
            _sp_ = _iu.spec_from_file_location("inserts_v2", os.path.join(P, "edit", "inserts_v2", "build.py")); V2 = _iu.module_from_spec(_sp_); _sp_.loader.exec_module(V2)
            shutil.copytree(os.path.join(P, "edit", "inserts_v2", "hf", "parts"), os.path.join(M, "parts"), dirs_exist_ok=True)
        _h, _j = V2.scene(int(n), a, d, img="media/parts/", track=1 if str(n) in OVER else 0, over=str(n) in OVER, film=True)
        H.append(_h); J.extend(_j); RS = True
    elif x["kind"] == "insert" and x.get("video"):
        H.append(f'<video id="i{n}" class="clip fill{" over" if str(n) in OVER else ""}" data-start="{a}" data-duration="{d:.3f}" data-media-start="0" data-track-index="{1 if str(n) in OVER else 0}" src="{x["src"]}{BUST(x["src"])}" muted playsinline></video>')
    elif x["kind"] in ("insert", "end") and (ins.get(str(n)) or {}).get("scene"):
        import realscenes; _h = realscenes.build(n, ins[str(n)], a, d, M)
        if str(n) in OVER: _h = _h.replace('data-track-index="0"', 'data-track-index="1"', 1).replace('class="clip ', 'class="clip over ', 1)   # a cutaway sits on top of the running take
        H.append(_h); RS = True; J.extend(realscenes.JS); realscenes.JS.clear()
    elif x["kind"] == "insert":
        img = f'<img id="i{n}" class="ins" src="{x["src"]}">' if x["src"] else f'<div class="ins ph">{x["pic"]}</div>'
        H.append(f'<div class="clip real" data-start="{a}" data-duration="{d}" data-track-index="0">{img}<div class="rtag mono">{x["label"]}</div></div>')
        # no edit-made zoom/slide (owner, 2026-12-04: "weird auto zoom"): motion comes from the model footage only
    else:
        # END SCENE (owner, 2026-12-04 "ending scene with aesthetic subtitle"): the film's own lamp-on-felt ground, the
        # moral in the subtitle serif, one amber hairline (the lamp), the brand in its accent. Calm motion only.
        ew = "".join(f'<span class="ew">{w}</span> ' for w in "Read the tell.".split())
        H.append(f'<div id="endc" class="clip end" data-start="{a}" data-duration="{d}" data-track-index="0"><div class="endk mono">Every store has a tell</div><div class="endt">{ew}</div><div class="endl"></div><div class="endu">{hconf.brand()["domain"]}</div></div>')
        J.append(f'tl.fromTo("#endc .endk",{{opacity:0,y:12}},{{opacity:1,y:0,duration:.52,ease:"expo.out",immediateRender:false}},{a + .15:.3f});')
        J.append(f'tl.fromTo("#endc .ew",{{opacity:0,y:18}},{{opacity:1,y:0,duration:.52,ease:"expo.out",stagger:.09,immediateRender:false}},{a + .35:.3f});')
        J.append(f'tl.fromTo("#endc .endl",{{scaleX:0}},{{scaleX:1,duration:.7,ease:"expo.out",immediateRender:false}},{a + .8:.3f});')
        J.append(f'tl.fromTo("#endc .endu",{{opacity:0,y:12}},{{opacity:1,y:0,duration:.52,ease:"expo.out",immediateRender:false}},{a + 1.0:.3f});')
    line = spoken_text(x.get("line") or "")
    if not FULL and x["kind"] == "take" and CUTCAP: line = ""   # spoken captions come from the cut's own audio (below)
    if line and (ins.get(str(n)) or {}).get("scene", {}).get("kind") == "swap": line = ""
    if x.get("video") or x.get("v2"): line = ""   # a v2 insert carries its own caption   # the end card types its own line
    if line and x["kind"] != "end":
        # CINEMATIC SUBTITLE: italic serif, words rise in on the calm clock (0.52 s, 90 ms stagger), fade out 0.25 s before the cut
        ci = len(J); ws = "".join(f'<span class="w{" acc" if w.startswith("*") else ""}">{w.strip("*")}</span> ' for w in line.split())
        mute = " mute" if line.replace("*", "") in SILENT else ""
        H.append(f'<div id="cap{ci}" class="clip cap{mute}" data-start="{a}" data-duration="{d:.3f}" data-track-index="2">{ws}</div>')
        J.append(f'tl.fromTo("#cap{ci} .w",{{opacity:0,y:16}},{{opacity:1,y:0,duration:.52,ease:"expo.out",stagger:.09,immediateRender:false}},{a + .05:.3f});')
        if d > .8: J.append(f'tl.to("#cap{ci}",{{opacity:0,duration:.25,ease:"power1.in"}},{a + d - .27:.3f});')

# CODED OVERLAYS over a take window (opt-in, 2026-12-08, Marketing Museum): edit/inserts.json "_overlays" {"<id>": {"take": "A", "at": 8.16, "to": 12.48,
# "video": "edit/hf_banner/renders/x.mp4"}} plays a rendered coded clip (plate + effect, muted) on track 1 ABOVE the running take from second `at` to `to` of
# the take, so the take's own sound never stops. No "_overlays" key, no video file yet, or the window not in this cut = nothing happens (no other project is touched).
for k_, o_ in (ins.get("_overlays") or {}).items():
    if k_.startswith("_") or not isinstance(o_, dict) or not o_.get("video") or o_.get("off"): continue
    vp_ = os.path.join(P, o_["video"])
    if not os.path.exists(vp_): print(f"overlay {k_}: {o_['video']} not built yet, skipped"); continue
    y_ = next((y for y in clips if y["kind"] == "take" and y.get("src") == f"media/take_{o_['take']}.mp4" and float(y["ms"]) - 1e-3 <= o_["at"] and o_["to"] <= float(y["ms"]) + float(y["use"]) + 1e-3), None)
    if not y_: print(f"overlay {k_}: take {o_['take']} {o_['at']}-{o_['to']} s is not in this cut, skipped"); continue
    oid_ = re.sub(r"\W", "", k_); shutil.copy(vp_, os.path.join(M, f"ov_{oid_}.mp4")); a_ = round(y_["a"] + o_["at"] - float(y_["ms"]), 3)
    H.append(f'<video id="ov{oid_}" class="clip fill over" data-start="{a_}" data-duration="{o_["to"] - o_["at"]:.3f}" data-media-start="0" data-track-index="1" src="media/ov_{oid_}.mp4{BUST(f"media/ov_{oid_}.mp4")}" muted playsinline></video>')
    print(f"overlay {k_}: {o_['video']} over take {o_['take']} {o_['at']}-{o_['to']} s -> film {a_}-{round(a_ + o_['to'] - o_['at'], 3)}")

# VOICE SUBTITLES (owner, 2026-12-04: "render the whole voice line and fit subtitle by whisper"): edit/vo/words.json from
# tools/vo_take.py; each phrase is on screen while it is spoken, each word rises in AT ITS OWN whisper time
for ph in VOX:
    ci = len(J); a = ph["start"]; d = max(.4, ph["end"] - a)
    ws = "".join(f'<span class="w{" acc" if w["w"].startswith("*") else ""}">{w["w"].strip("*")}</span> ' for w in ph["words"])
    H.append(f'<div id="cap{ci}" class="clip cap" data-start="{a:.3f}" data-duration="{d:.3f}" data-track-index="2">{ws}</div>')
    for k, w in enumerate(ph["words"]):
        J.append(f'tl.fromTo("#cap{ci} .w:nth-child({k + 1})",{{opacity:0,y:14}},{{opacity:1,y:0,duration:.42,ease:"expo.out",immediateRender:false}},{max(a, w["t"] - .06):.3f});')
    J.append(f'tl.to("#cap{ci}",{{opacity:0,duration:.2,ease:"power1.in"}},{a + d - .2:.3f});')

# SOUND (owner, 2026-12-04 "let me preview + sound"): the voice + bed mix (edit/vo/mix.wav, built from edit/vo/plan.json)
# plays in the Studio and the render as one audio clip across the whole film
MIX = os.path.join(P, "edit", "vo", "mix.wav")
if FULL and os.path.exists(MIX):
    shutil.copy(MIX, os.path.join(M, "mix.wav"))
    H.append(f'<audio id="mix" class="clip" data-start="0" data-duration="{dur_total}" data-track-index="3" data-volume="1" src="media/mix.wav{BUST("media/mix.wav")}"></audio>')
# TAKE SOUND (owner, 2026-12-05 "why no sound?"): voices are generated IN the takes (brief tags TAKE), so with no
# ElevenLabs mix the preview plays the takes' own audio: every take range at its place on the timeline, mixed into one track.
# (The <video> tags stay muted: one audio clip keeps Studio scrubbing and the render in sync.)
elif any(x["kind"] == "take" for x in clips):
    import subprocess as _sp
    tk = [x for x in clips if x["kind"] == "take"]; ins_args, fl = [], []
    # a cut segment that starts at/after its file's end or is ~0 long has no audio packets and kills the whole mix
    # (first real cut of The Interrogation, 2026-12-05): skip it and say so
    bad = [x for x in tk if float(x["use"]) < 0.05 or float(x["ms"]) >= length(os.path.join(OUT, x["src"])) - 0.05]
    for x in bad: print(f'take sound: skipped shot {x["n"]} ({x["src"]} from {float(x["ms"]):.2f}s, {float(x["use"]):.2f}s): no audio there')
    tk = [x for x in tk if x not in bad]
    # L-CUT (the owner Studio 2026-12-05 "voice cut off too soon" at 0:36.7): Seedance lets a line run past its own cut; when
    # the next clip is silent (a real-screen insert, a board) or another take, the voice tail plays on under it (up to 1 s)
    order = [x for x in clips if x["kind"] != "caponly" and str(x["n"]) not in OVER]   # a cutaway is not a cut in the sound
    def tail(x):
        if FULL or x.get("g") not in report or not report[x["g"]].get("take"): return 0.0
        i = order.index(x); nx = order[i + 1] if i + 1 < len(order) else None
        if nx is not None and nx["kind"] == "take" and nx.get("g") == x.get("g"): return 0.0   # same take continues: audio is continuous
        lj = LJ(os.path.join(P, "takes", report[x["g"]]["take"]))
        end = float(x["ms"]) + float(x["use"])
        over = [h["end"] for h in (json.load(open(lj)) if os.path.exists(lj) else []) if h["start"] < end < h["end"]]
        return min(1.0, max(over) + 0.15 - end) if over else 0.0
    for k, x in enumerate(tk):
        tl_ = tail(x)
        if tl_ > 0: print(f"L-cut: shot {x['n']} voice runs {tl_:.2f} s past its cut")
        ins_args += ["-ss", f'{float(x["ms"]):.3f}', "-t", f'{float(x["use"]) + tl_:.3f}', "-i", os.path.join(OUT, x["src"])]
        ms = int(round(float(x["a"]) * 1000)); fl.append(f"[{k}:a]aresample=48000,adelay={ms}|{ms}[a{k}]")
    fl.append("".join(f"[a{k}]" for k in range(len(tk))) + f"amix=inputs={len(tk)}:normalize=0,apad,atrim=0:{dur_total}[out]")
    r = _sp.run(["ffmpeg", "-v", "error", "-y", *ins_args, "-filter_complex", ";".join(fl), "-map", "[out]", "-ac", "2", os.path.join(M, "takes_audio.wav")], capture_output=True, text=True)
    if r.returncode == 0:
        src_a = "media/takes_audio.wav"
        SC = next((f for f in (os.path.join(P, "edit", "score", "score_cut.mp3"), os.path.join(P, "edit", "score", "score.mp3")) if os.path.exists(f)), None)
        GAIN = ""
        if SC and not FULL:   # per-clip music levels from plan.json "clip_gain" {n: gain}: a dip the generation ignored
            _cg = json.load(open(os.path.join(P, "edit", "score", "plan.json"))).get("clip_gain", {}) if os.path.exists(os.path.join(P, "edit", "score", "plan.json")) else {}
            _ex = "1"
            for x in clips:
                g_ = _cg.get(str(x["n"]))
                if isinstance(g_, (int, float)): _ex = f"if(between(t,{x['a']:.3f},{x['b']:.3f}),{g_},{_ex})"
            if _ex != "1": GAIN = f"volume='{_ex}':eval=frame,"
        if not FULL and STEMS:
            # SEPARATE AUDIO PER ASSET (owner, 2026-12-05: "because you merge the audio you cant fix it, separate them and
            # accordingly to each assets"; "volume normalize for new fix + background music intuitive stable volume"):
            # every take clip is its own <audio> (its window + L-cut tail), brought to one dialogue loudness, and the score is
            # its own steady <audio>; each can be turned up or down in the Studio. clip_gain dips become a volume lane.
            def lufs(f):
                o = _sp.run(["ffmpeg", "-hide_banner", "-i", f, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
                m_ = re.findall(r"I:\s+(-?[0-9.]+) LUFS", o); return float(m_[-1]) if m_ else None
            DIAL = -13.0; AV = AUDIO_VOL; gains = {}
            for k, x in enumerate(tk):
                tl_ = tail(x); L_ = float(x["use"]) + tl_; f_ = os.path.join(M, f"a_{x['n']}.wav")
                raw = os.path.join(M, f"_raw_{x['n']}.wav")
                _sp.run(["ffmpeg", "-v", "error", "-y", "-ss", f'{float(x["ms"]):.3f}', "-t", f"{L_:.3f}", "-i", os.path.join(OUT, x["src"]), "-vn", "-ac", "2", "-ar", "48000", raw])
                lv = lufs(raw)
                lj = LJ(os.path.join(P, "takes", report[x["g"]]["take"])) if x.get("g") in report and report[x["g"]].get("take") else ""
                spoken = any(float(x["ms"]) <= (h["start"] + h["end"]) / 2 < float(x["ms"]) + L_ for h in (json.load(open(lj)) if lj and os.path.exists(lj) else []))
                g_db = max(-24.0, min(20.0, DIAL - lv)) if (spoken and lv is not None and lv > -60) else None
                gains[x["n"]] = (g_db, x.get("g"))
                x["_raw"], x["_L"], x["_f"] = raw, L_, f_
            for x in tk:   # no line in the clip (room tone): the same gain as its take's spoken clips, so the room stays level
                g_db, g = gains[x["n"]]
                if g_db is None:
                    same = [v for v, gg in gains.values() if gg == g and v is not None]; g_db = sorted(same)[len(same) // 2] if same else 0.0
                g_db += AV.get(str(x["n"]), 0.0)   # edit/audio.json {"23": -2.0}: a per-clip trim in dB
                fo = max(0.0, x["_L"] - 0.03)
                # DEPTH (owner, 2026-12-06 "it feels mono and lacks depth"): the takes are dual-mono (side 30 dB under mid) and Seedance
                # delivers 32 kHz. The voice stays dry in the centre; a short DECORRELATED stereo room (different echo taps + a 13 ms
                # offset on one side) sits under it, plus a rumble cut and a little presence. The width itself comes from the room,
                # the ambience track and the score.
                _sp.run(["ffmpeg", "-v", "error", "-y", "-i", x["_raw"], "-filter_complex",
                         # research 2026-12-06 (Sound On Sound fake-M/S; a mono-movie decorrelation patent; AI-dialogue mixing guides):
                         # keep the speech band (300 Hz-3 kHz) dry, centred, mono; widen only OUTSIDE it (the HF "air" gets a 9 ms Haas
                         # offset, the room is high-passed so the low end stays mono-safe); AI voices run harsh at 2-4 kHz: cut, never boost;
                         # a little low-mid warmth for thin takes.
                         f"[0:a]aresample=48000,volume={g_db:.2f}dB,highpass=f=80,equalizer=f=180:t=q:w=1:g=1.5,equalizer=f=3000:t=q:w=1:g=-1.5,asplit=3[d][w][h];"
                         "[w]pan=stereo|c0=c0|c1=c1,aecho=0.8:0.6:41|67:0.32|0.22,adelay=0|13,highpass=f=200,lowpass=f=7000,volume=0.32[wr];"
                         "[h]highpass=f=3500,pan=stereo|c0=c0|c1=c1,adelay=0|9,volume=0.28[hw];"
                         f"[d][wr][hw]amix=inputs=3:normalize=0,alimiter=limit=0.8:level=0,afade=t=in:d=0.012,afade=t=out:st={fo:.3f}:d=0.03[o]",
                         "-map", "[o]", "-ac", "2", x["_f"]])
                os.remove(x["_raw"])
                H.append(f'<audio id="a{x["n"]}" class="clip" data-start="{x["a"]}" data-duration="{x["_L"]:.3f}" data-track-index="{3 + tk.index(x) % 2}" data-volume="1" src="media/a_{x["n"]}.wav{BUST("media/a_" + str(x["n"]) + ".wav")}"></audio>')
                print(f"audio: shot {x['n']} {g_db:+.1f} dB" + (" (room)" if gains[x["n"]][0] is None else ""))
            # NIGHT AIR (2026-12-06): one quiet stereo ambience under the whole cut, left and right from DIFFERENT noise (true width),
            # low-passed, with a slow swell like water and wind. edit/audio.json "ambience": 0-1 sets its level in the Studio.
            amb = os.path.join(M, "ambience.wav")
            _sp.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"anoisesrc=color=brown:seed=7:d={dur_total:.2f}:r=48000", "-f", "lavfi", "-i", f"anoisesrc=color=brown:seed=91:d={dur_total:.2f}:r=48000",
                     "-filter_complex", "[0:a]lowpass=f=500,tremolo=f=0.13:d=0.5[l];[1:a]lowpass=f=520,tremolo=f=0.11:d=0.5[r];[l][r]join=inputs=2:channel_layout=stereo,loudnorm=I=-40:LRA=5:TP=-9[o]",
                     "-map", "[o]", amb])
            H.append(f'<audio id="ambience" class="clip" data-start="0" data-duration="{dur_total}" data-track-index="6" data-volume="{AV.get("ambience", 1.0)}" src="media/ambience.wav{BUST("media/ambience.wav")}"></audio>')
            if SC:
                # the score evened to ONE steady level under the voices (no sidechain pumping): loudnorm with a narrow range
                _sp.run(["ffmpeg", "-v", "error", "-y", "-i", SC, "-af", f"aresample=48000,loudnorm=I={MUSIC_LUFS}:LRA=4:TP=-3,afade=t=out:st={max(0, dur_total - 0.6):.3f}:d=0.6", "-ar", "48000", os.path.join(M, "music.wav")])
                pts = []
                for x in clips:
                    g_ = _cg.get(str(x["n"])) if (_cg := (json.load(open(os.path.join(P, "edit", "score", "plan.json"))).get("clip_gain", {}) if os.path.exists(os.path.join(P, "edit", "score", "plan.json")) else {})) else None
                    if isinstance(g_, (int, float)):
                        a_, b_ = float(x["a"]), float(x["b"])
                        pts += [{"t": round(max(0, a_ - .25), 3), "v": 1}, {"t": round(a_ + .05, 3), "v": g_}, {"t": round(b_ - .05, 3), "v": g_}, {"t": round(b_ + .25, 3), "v": 1}]
                auto = (" data-automation='" + json.dumps({"version": 1, "lanes": [{"target": "volume", "points": [{"t": 0, "v": 1}] + pts + [{"t": round(dur_total, 3), "v": 1}]}]}) + "'") if pts else ""
                H.append(f'<audio id="music" class="clip" data-start="0" data-duration="{dur_total}" data-track-index="5" data-volume="{AV.get("music", 1.0)}"{auto} src="media/music.wav{BUST("media/music.wav")}"></audio>')
        elif SC and not FULL:
            # MUSIC BED (owner, 2026-12-05 "need elevenlabs music bed for the trope", tools/score.py): the score under the
            # takes' own sound, ducked by the voices (sidechain), the whole mix at -14 LUFS for TikTok / Shorts
            rm = _sp.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(M, "takes_audio.wav"), "-i", SC, "-filter_complex",
                          "[0:a]aresample=48000,asplit=2[v][sc];[1:a]aresample=48000,volume=0.55," + GAIN + "apad[m];"
                          "[m][sc]sidechaincompress=threshold=0.03:ratio=6:attack=15:release=350[md];"
                          f"[v][md]amix=inputs=2:normalize=0,atrim=0:{dur_total},loudnorm=I=-14:TP=-1.5:LRA=11[out]",
                          "-map", "[out]", "-ac", "2", "-ar", "48000", os.path.join(M, "cut_mix.wav")], capture_output=True, text=True)
            if rm.returncode == 0: src_a = "media/cut_mix.wav"
            else: print("music bed: mix failed:", rm.stderr[-300:])
        if FULL or not STEMS: H.append(f'<audio id="mix" class="clip" data-start="0" data-duration="{dur_total}" data-track-index="3" data-volume="1" src="{src_a}{BUST(src_a)}"></audio>')
        if not FULL and CUTCAP:
            # CAPTIONS FROM THE CUT'S OWN SOUND (self-audit 2026-12-05, the owner "weird"): whisper on the assembled track, each
            # story DIALOGUE line aligned to where it is actually heard; the take-level word times were up to 2 s off
            import tempfile
            st_ = open(os.path.join(P, "story.md"), encoding="utf-8").read()
            dl = re.findall(r'^- [\w-]+\s*\[[^\]]*\]\s*(?:\([^)]*\)\s*)?:\s*"(.+)"\s*$', re.search(r"^## DIALOGUE.*?(?=^## |\Z)", st_, re.S | re.M).group(0), re.M)
            td = tempfile.mkdtemp(); pf = os.path.join(td, "p.md"); vf = os.path.join(td, "cut.mp4")
            open(pf, "w").write("AUDIO\n" + "".join(f'{k}s x: "{l}"\n' for k, l in enumerate(dl)) + "HOLD FOR\n")
            _sp.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=black:s=64x64:d={dur_total}", "-i", os.path.join(M, "takes_audio.wav"), "-shortest", "-c:v", "libx264", "-c:a", "aac", vf])
            _sp.run([sys.executable, "-I", os.path.join(HERE_, "transcribe.py"), P, vf, "--prompt", pf], capture_output=True, text=True)
            lj = vf[:-4] + ".lines.json"
            HL = sorted(json.load(open(lj)) if os.path.exists(lj) else [], key=lambda h: h["start"])
            # one caption per SENTENCE at its own heard time (a two-sentence line showed its second half ~3 s early)
            wj = vf[:-4] + ".words.json"; WD = [w for s_ in (json.load(open(wj)) if os.path.exists(wj) else []) for w in s_["words"]]
            sp = []
            for hl in HL:
                ss = [x.strip() for x in re.split(r"(?<=[.?!])\s+", hl["text"]) if x.strip()]
                ws_ = [w for w in WD if hl["start"] - .05 <= w["s"] <= hl["end"] + .05]
                if len(ss) < 2 or not ws_: sp.append(hl); continue
                tot = sum(len(x.split()) for x in ss); k0 = 0
                for x in ss:
                    n_ = len(x.split()); i0 = min(len(ws_) - 1, round(k0 * len(ws_) / tot)); i1 = min(len(ws_) - 1, max(i0, round((k0 + n_) * len(ws_) / tot) - 1))
                    sp.append({"start": ws_[i0]["s"], "end": ws_[i1]["e"], "text": x}); k0 += n_
            nw = lambda s_: re.sub(r"[^a-z0-9]", "", s_.lower())
            for h_ in sp:   # snap to the sentence's own first word as heard ("Your best seller" sat 1.1 s early)
                f0 = nw(h_["text"].split()[0]) if h_["text"].split() else ""
                hit = [w for w in WD if h_["start"] - .1 <= w["s"] < h_["end"] and nw(w["w"]) == f0]
                if hit: h_["start"] = hit[0]["s"]
            HL = sorted(sp, key=lambda h: h["start"])
            # owner, 2026-12-06 "doubled subtitle": the transcriber smears a sentence's first word back into the silence
            # before it ("Your ad." showed 1.4 s early, on top of "Anyone can look."). Snap each start to the voice's real
            # onset in the cut's own audio: if the start sits in silence, move it to the first 60 ms of speech within 1.6 s.
            try:
                import numpy as _np
                _raw = _sp.run(["ffmpeg", "-v", "error", "-i", os.path.join(M, "takes_audio.wav"), "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], capture_output=True).stdout
                _a = _np.frombuffer(_raw, _np.int16).astype(float); _hop = 160   # 20 ms
                _db = _np.array([20 * _np.log10(_np.sqrt((_a[i:i + _hop] ** 2).mean()) + 1) for i in range(0, len(_a) - _hop, _hop)])
                _thr = _np.percentile(_db, 20) + 12
                _lv = lambda t0, t1: _db[max(0, int(t0 / .02)):max(int(t0 / .02) + 1, int(t1 / .02))]
                # speech runs: voiced stretches split by >= 0.24 s of silence; captions take runs IN ORDER, each a later run
                _v = _db > _thr; runs = []; k = 0
                while k < len(_v):
                    if _v[k:k + 3].all():
                        j = k
                        while j < len(_v) and _v[j:j + 12].any(): j += 1
                        runs.append((k * .02, j * .02)); k = j
                    else: k += 1
                last = -1
                for hl in HL:
                    cand = [i for i, (r0, r1) in enumerate(runs) if i > last and r1 > hl["start"] - .05]
                    if not cand: continue
                    i = cand[0]; r0 = runs[i][0]
                    if r0 - hl["start"] > 1.8: continue   # no run near: keep the transcribed time
                    if abs(r0 - hl["start"]) > .1: print(f"caption onset: '{hl['text'][:30]}' {hl['start']:.2f} -> {r0:.2f}")
                    _ns = max(r0, hl["start"] - .3) if r0 < hl["start"] else r0
                    hl["end"] = hl["end"] + max(0, _ns - hl["start"]); hl["start"] = _ns   # a moved caption keeps its length
                    last = i
            except Exception as _e: print("caption onset snap skipped:", _e)
            # owner, 2026-12-06 "mis match subtitle - audit": the cut-level transcription can place a line seconds off ("...Most
            # never open it." sat 2.9 s early, beyond the onset snap's 1.8 s reach). Cross-check every caption against the SAME
            # line in its own take's transcript, mapped through the cut; when they disagree by > 0.8 s the take wins.
            try:
                nw2 = lambda s_: re.sub(r"[^a-z0-9]", "", s_.lower()); TL = []
                for g_, r_ in report.items():
                    lj2 = os.path.join(P, "takes", r_["take"][:-4] + ".lines.json")
                    if not os.path.exists(lj2): continue
                    for ln in json.load(open(lj2)):
                        for y in clips:
                            if y.get("src") == f"media/take_{g_}.mp4" and y["kind"] == "take" and float(y["ms"]) - .05 <= ln["start"] < float(y["ms"]) + float(y["use"]):
                                TL.append((nw2(ln["text"]), y["a"] + ln["start"] - float(y["ms"])))
                for hl in HL:
                    k2 = nw2(hl["text"])
                    m2 = [ts for tx, ts in TL if len(k2) >= 6 and len(hl["text"].split()) >= 2 and tx == k2]   # the same whole line only (take lines join sentences); never a one-word line ("Hottest?" matched the smiley's "Hottest thing...", 2026-12-07)
                    if m2:
                        best = min(m2, key=lambda ts: abs(ts - hl["start"]))
                        voiced = ("_db" in dir() and len(_lv(best, best + .5)) and (_lv(best, best + .5) > _thr).mean() > .5)
                        if abs(best - hl["start"]) > 1.8 and voiced:   # beyond the onset snap's reach, and a voice is really there
                            print(f"caption take-check: '{hl['text'][:30]}' {hl['start']:.2f} -> {best:.2f}")
                            ln_ = hl["end"] - hl["start"]; hl["start"] = round(best, 3); hl["end"] = round(best + ln_, 3)
            except Exception as _e: print("caption take-check skipped:", _e)
            HL = sorted(HL, key=lambda h: h["start"])
            for k_, hl in enumerate(HL):
                ci = len(J); ca = round(hl["start"] - .05, 3); cd = round(hl["end"] - hl["start"] + .45, 3)
                if k_ + 1 < len(HL): cd = round(max(.25, min(cd, HL[k_ + 1]["start"] - .1 - ca)), 3)   # never two captions at once
                ws = "".join(f'<span class="w">{w}</span> ' for w in say.caption(hl["text"]).split())
                H.append(f'<div id="cap{ci}" class="clip cap" data-start="{ca}" data-duration="{cd}" data-track-index="2">{ws}</div>')
                J.append(f'tl.fromTo("#cap{ci} .w",{{opacity:0,y:16}},{{opacity:1,y:0,duration:.4,ease:"expo.out",stagger:.06,immediateRender:false}},{ca + .02:.3f});')
                J.append(f'tl.to("#cap{ci}",{{opacity:0,duration:.2,ease:"power1.in"}},{ca + cd - .22:.3f});')
            if not os.path.exists(lj): print("cut captions: transcription failed, no spoken captions")
    else: print("take sound: ffmpeg failed:", r.stderr[-300:])

# design-kit moves (realscenes.py): the kit's dom adapter bundled once into templates/daily-short/moves.js (esbuild, see
# design-kit/bin/moves-hf-demo.mjs) and played on this composition's GSAP clock
if RS:
    import realscenes
    for f in ("moves.js", "kit-core.css"): shutil.copy(os.path.join(T, f), OUT)
RSCSS = realscenes.CSS.replace("{", "{{").replace("}", "}}") if RS else ""
RSCSS = RSCSS.replace("{{", "{").replace("}}", "}")
if "V2" in globals(): RSCSS += "\n@font-face{font-family:'Inter';font-weight:500;src:url(fonts/inter-0.woff2) format('woff2')}" + V2.CSS + "\n.cap{z-index:6}"   # the spoken subtitle stays readable over a cutaway
KITHEAD = '<link rel="stylesheet" href="kit-core.css"><script src="moves.js"></script>' if RS else ""
KITCLOCK = (f'const kmv = window.KitMoves.hyperframes(document.getElementById("root"), tl, {dur_total}, {{ fps: 24 }});'
            'window.addEventListener("hf-seek", (e) => kmv.seek(e.detail?.time ?? 0));') if RS else ""
html = f'''<!DOCTYPE html>
<html lang="en" data-resolution="portrait"><head><meta charset="UTF-8"><meta name="viewport" content="width=1080, height=1920">
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
{KITHEAD}<style>
@font-face{{font-family:'Inter';font-weight:800;src:url(fonts/inter-0.woff2) format('woff2')}}
@font-face{{font-family:'Instrument Serif';font-style:italic;src:url(fonts/instrumentserif-4.woff2) format('woff2')}}
@font-face{{font-family:'Plex Mono';src:url(fonts/ibmplexmono-5.woff2) format('woff2')}}
*{{margin:0;padding:0;box-sizing:border-box}} html,body{{width:1080px;height:1920px;overflow:hidden;background:#0b0f14}}
#root{{position:relative;width:100%;height:100%;font-family:'Inter',system-ui,sans-serif;overflow:hidden;color:#f3efe6}}
.fill{{position:absolute;inset:0;width:1080px;height:1920px;object-fit:cover}}
.board{{position:absolute;inset:0;background:#e9e6df;display:flex;align-items:center;justify-content:center}}
.sbimg{{width:1080px;height:1920px;object-fit:contain;filter:contrast(1.05)}}
.btag,.rtag{{position:absolute;left:60px;top:70px;font-size:26px;letter-spacing:.14em;text-transform:uppercase;padding:10px 18px;border-radius:999px}}
.btag{{background:#141a21;color:#ffb766}} .rtag{{background:#ffb766;color:#141a21}}
.mono{{font-family:ui-monospace,monospace;font-weight:600}}
.real{{position:absolute;inset:0;background:radial-gradient(900px 1100px at 90% -10%,rgba(255,170,92,.30),transparent 60%),#0d262c;display:flex;align-items:center;justify-content:center}}
.ins{{width:980px;max-height:1400px;object-fit:contain;border-radius:28px;box-shadow:0 40px 90px -30px rgba(0,0,0,.7);background:#fff}}
.ph{{padding:60px;color:#141a21;font-size:44px;font-weight:800}}
.end{{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;background:radial-gradient(700px 520px at 50% 34%,rgba(255,183,102,.20),transparent 70%),radial-gradient(1400px 900px at 50% 120%,#0f3a33,transparent 70%),#081a1d}}
.endk{{font-family:'Plex Mono',ui-monospace,monospace;font-size:26px;letter-spacing:.32em;text-transform:uppercase;color:rgba(243,239,230,.62)}}
.endt{{margin-top:34px;font-family:'Instrument Serif',serif;font-style:italic;font-size:150px;line-height:1;letter-spacing:-.01em;color:#f3efe6}}
.ew{{display:inline-block}}
.endl{{width:220px;height:2px;margin:56px 0 46px;background:#ffb766;transform-origin:50% 50%}}
.endu{{font-family:'Inter',sans-serif;font-weight:800;font-size:60px;letter-spacing:-.02em;color:#8f9bff}}
.cap{{position:absolute;left:80px;right:80px;top:1500px;text-align:center;font-family:'Instrument Serif',Georgia,serif;font-style:italic;font-size:76px;line-height:1.08;letter-spacing:-.005em;color:#f6f1e7;text-shadow:0 2px 3px rgba(0,0,0,.55),0 10px 40px rgba(0,0,0,.65)}}
.cap .w{{display:inline-block}} .cap .acc{{color:#ffcf96}}
.cap.mute{{top:1250px;left:50%;right:auto;transform:translateX(-50%);white-space:nowrap;font-family:'Plex Mono',ui-monospace,monospace;font-style:normal;font-size:40px;letter-spacing:.2em;text-transform:uppercase;color:#1a1410;background:#efe6d2;padding:22px 34px 20px;border-radius:10px;text-shadow:none;box-shadow:0 24px 50px -18px rgba(0,0,0,.8)}}
{RSCSS}
.over{{z-index:5}}
.shade{{position:absolute;left:0;right:0;bottom:0;height:540px;background:linear-gradient(to top,rgba(4,10,12,.72),rgba(4,10,12,.34) 45%,transparent);pointer-events:none}}
</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{dur_total}" data-fps="24" data-width="1080" data-height="1920" data-brand="{hconf.brand()["name"].lower()}">
{chr(10).join(H)}
<div id="shade-bottom" class="clip shade" data-start="0" data-duration="{dur_total}" data-track-index="1"></div>
</div>
<script>
const tl = gsap.timeline({{ paused: true }});
{chr(10).join(J)}
{KITCLOCK}
window.__timelines = window.__timelines || {{}}; window.__timelines["main"] = tl; tl.seek(0);
</script></body></html>'''
# Light media (owner, 2026-12-07 "preview lag and stutter"; Studio: "The preview did not reload (it took too long to
# load)"): 61 of 106 MB were WAV (ambience at 192 kHz alone 36 MB). Every <audio> source becomes AAC 48 kHz 256k .m4a.
for _w in sorted(set(re.findall(r'src="(media/[^"?]+\.wav)', html))):
    _src, _dst = os.path.join(OUT, _w), os.path.join(OUT, _w[:-4] + ".m4a")
    if subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", _src, "-ar", "48000", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", _dst]).returncode == 0:
        html = re.sub(re.escape(_w) + r'(\?[^"]*)?"', _w[:-4] + '.m4a"', html); os.remove(_src)
# One file per shot (owner, 2026-12-07 "the hyperframe still stutter"): every shot is its own <video> that the runtime
# preloads from the FILE START, then hard-seeks mid-take when the clip begins (a decoder reset at every cut). Each shot
# now gets media/s_<id>.mp4 trimmed to its own window (keyframe first, every 0.5 s), played from 0: no seek at the cut.
from concurrent.futures import ThreadPoolExecutor as _TPE
_vt = re.findall(r'(<video id="(v\d+)"[^>]*data-duration="([0-9.]+)" data-media-start="([0-9.]+)"[^>]*src="(media/take_[A-Z]\.mp4)[^"]*")', html)
def _shot(x):
    tag, vid, d, ms, src = x; dst = f"media/s_{vid}.mp4"
    ok = subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", ms, "-i", os.path.join(OUT, src), "-t", f"{float(d) + .25:.3f}", "-an", "-c:v", "libx264",
                         "-preset", "medium", "-crf", "17", "-g", "12", "-keyint_min", "12", "-sc_threshold", "0", "-pix_fmt", "yuv420p",
                         "-movflags", "+faststart", os.path.join(OUT, dst)]).returncode == 0
    return tag, (re.sub(r'data-media-start="[0-9.]+"', 'data-media-start="0"', tag).replace(re.search(r'src="[^"]*"', tag).group(0), f'src="{dst}"') if ok else tag)
with _TPE(6) as _ex:
    for _old, _new in _ex.map(_shot, _vt): html = html.replace(_old, _new, 1)
for _t in set(re.findall(r'media/take_[A-Z]\.mp4', "".join(x[4] for x in _vt))):
    if _t not in html and os.path.exists(os.path.join(OUT, _t)): os.remove(os.path.join(OUT, _t))
open(os.path.join(OUT, "index.html"), "w").write(html)
# finish (2026-12-07): caption times from the cut's own audio (edit/capfix_<dir>.json, tools/capfix.py), then inserts and
# captions into sub-compositions (tools/hf_subcomp.py) so Studio lints clean. Both must run after every rebuild.
_cf = os.path.join(P, "edit", f"capfix_{os.path.basename(OUT)}.json")
if os.path.exists(_cf):
    subprocess.run([sys.executable, "-I", os.path.join(HERE, "capfix.py"), slug, "--dir", os.path.basename(OUT), "--fix", os.path.relpath(_cf, P)], check=True)
if "--no-subcomp" not in sys.argv:
    subprocess.run([sys.executable, "-I", os.path.join(HERE, "hf_subcomp.py"), slug, "--dir", os.path.basename(OUT)], check=True)
for g, r in report.items():
    if r.get("take"): print(g, r["take"], "cuts", r["cuts"], f"{r['found']}/{r['planned']} segments", "short:", [s["n"] for s in r["shots"] if s.get("short_by", 0) > 0])
    else: print(g, "no take yet: storyboard panels shown")
print("wrote", OUT, "- preview: python3 -I tools/studio.py", slug)
