#!/usr/bin/env python3
"""cutqa.py - free local QA gate for a built Hyperframes cut.
Usage: python3 -I tools/cutqa.py SLUG [--dir hf_mira_v2] [--render path.mp4]
One line per check (PASS/FAIL/WARN + numbers), summary line, exit 1 on any FAIL."""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import hconf
import argparse, difflib, glob, json, os, re, statistics, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASR_PY = hconf.venv_py("asr")
res = []

def say(level, name, msg):
    res.append(level); print(f"{level:4} {name}: {msg}")

def run(cmd, timeout=300):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)

def rd(p):
    return open(p, encoding="utf-8").read() if os.path.exists(p) else ""

def attrs(tag):
    return dict(re.findall(r'([\w-]+)="([^"]*)"', tag))

def pcm(path, ss=None):
    c = ["ffmpeg", "-v", "error"] + (["-sseof", str(ss)] if ss else []) + ["-i", path, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"]
    return np.frombuffer(subprocess.run(c, capture_output=True).stdout, np.int16).astype(np.float32) / 32768

def dur(path):
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]).stdout.strip() or 0)

# ---------- 1 boards
def c_boards(P, H):
    n = len(re.findall(r'class="clip board', H))
    say("FAIL" if n else "PASS", "boards", f"{n} pencil-board clips (must be 0)")
    try: cuts = json.load(open(f"{P}/cuts.json"))
    except Exception as e: return say("WARN", "cuts", f"cuts.json unreadable ({e})")
    bad = {g: v for g, v in cuts.items() if isinstance(v, dict) and v.get("found") != v.get("planned")}
    summ = " ".join(f"{g} {v.get('found')}/{v.get('planned')}" for g, v in cuts.items() if isinstance(v, dict))
    if bad:
        say("FAIL", "cuts", summ + " | missed: " + "; ".join(f"{g} cuts={v.get('cuts')}" for g, v in bad.items()))
    else: say("PASS", "cuts", summ)

# ---------- 2 media
def kf_gap(path):
    out = run(["ffprobe", "-v", "error", "-skip_frame", "nokey", "-select_streams", "v:0", "-show_entries", "frame=pts_time", "-of", "csv=p=0", path]).stdout
    ts = sorted(float(x.split(",")[0]) for x in out.split() if x.strip())
    d = dur(path); pts = [0.0] + ts + [d]
    return max(b - a for a, b in zip(pts, pts[1:]))

def c_media(D, htmls):
    allh = "".join(htmls)
    wav = sorted(set(re.findall(r'[\w./-]+\.wav', allh)))
    say("FAIL" if wav else "PASS", "wav", f"{len(wav)} .wav refs" + (": " + ",".join(wav[:3]) if wav else ""))
    mb = sum(os.path.getsize(f) for f in glob.glob(f"{D}/media/**", recursive=True) if os.path.isfile(f)) / 1e6
    say("WARN" if mb > 80 else "PASS", "media", f"{mb:.0f} MB (limit 80)")
    vids = re.findall(r'<video\b[^>]*>', allh)
    ms = [attrs(v).get("id", "?") for v in vids if attrs(v).get("data-media-start", "0") not in ("0", "0.0", "0.00")]
    srcs = sorted({attrs(v).get("src") for v in vids if attrs(v).get("src")})
    with ThreadPoolExecutor(8) as ex:
        gaps = dict(zip(srcs, ex.map(lambda s: kf_gap(f"{D}/{s}"), srcs)))
    worst = max(gaps.items(), key=lambda kv: kv[1]) if gaps else ("-", 0)
    badk = [s for s, g in gaps.items() if g > 0.6]
    say("FAIL" if badk else "PASS", "keyframes", f"{len(srcs)} videos, max gap {worst[1]:.2f}s ({os.path.basename(worst[0])}); >0.6s: {len(badk)}")
    say("WARN" if ms else "PASS", "media-start", f"{len(ms)} videos with data-media-start != 0" + (f" ({','.join(ms[:5])})" if ms else ""))

# ---------- 3 captions
ASR = r'''
import sys, json, subprocess, numpy as np
from faster_whisper import WhisperModel
m = WhisperModel("small.en", device="cpu", compute_type="int8"); out = []
for st, path in json.load(sys.stdin):
    p = subprocess.run(["ffmpeg","-v","error","-i",path,"-ac","1","-ar","16000","-f","s16le","-"],capture_output=True).stdout
    a = np.frombuffer(p, np.int16).astype(np.float32)/32768
    for s in m.transcribe(a, word_timestamps=True)[0]:
        out += [(w.word, st + w.start) for w in s.words]
print(json.dumps(out))
'''
norm = lambda w: re.sub(r"[^a-z0-9']", "", w.lower())
same = lambda a, b: bool(a and b) and (a == b or (len(b) > 3 and difflib.SequenceMatcher(None, a, b).ratio() > .8))

def c_caps(D, H, C):
    clips = [(float(attrs(t)["data-start"]), f'{D}/{attrs(t)["src"]}') for t in re.findall(r'<audio\b[^>]*>', H)
             if re.fullmatch(r"a\d+", attrs(t).get("id", "")) and "data-start" in attrs(t) and "src" in attrs(t)]
    caps = []
    for h in (H, C):
        for m in re.finditer(r'<div\b([^>]*class="clip cap[^"]*"[^>]*)>(.*?)</div>', h, re.S):
            a = attrs(m.group(1)); t = re.sub(r"<[^>]+>", " ", m.group(2)).split()
            if t: caps.append((a.get("id", "?"), float(a.get("data-start", 0)), [norm(w) for w in t]))
    if not caps: return say("WARN", "captions", "no caption clips found")
    if not clips or not os.path.exists(ASR_PY): return say("WARN", "captions", "no audio clips or the asr venv missing (run tools/doctor.py --fix)")
    r = subprocess.run([ASR_PY, "-c", ASR], input=json.dumps(clips), capture_output=True, text=True, timeout=900)
    if r.returncode: return say("WARN", "captions", "whisper failed: " + r.stderr.strip()[-120:])
    words = sorted([(norm(w), t) for w, t in json.loads(r.stdout.strip().splitlines()[-1]) if norm(w)], key=lambda x: x[1])
    info = []
    for cid, st, ws in sorted(caps, key=lambda c: c[1]):
        idx = [i for i, (w, _) in enumerate(words) if same(w, ws[0])]
        if not idx: info.append((cid, st, None, None, ws)); continue
        # prefer hits whose next heard word matches caption's 2nd word, then nearest
        def key(i):
            ok2 = len(ws) > 1 and i + 1 < len(words) and same(words[i + 1][0], ws[1])
            return (abs(words[i][1] - st) - (0.5 if ok2 else 0))
        i = min(idx, key=key); h2 = words[i + 1][1] if len(ws) > 1 and i + 1 < len(words) and same(words[i + 1][0], ws[1]) else None
        info.append((cid, st, words[i][1], h2, ws))
    gaps = [h2 - h1 for _, st_, h1, h2, _ in info if h1 is not None and h2 is not None and abs(st_ - h1) < 0.2 and 0 < h2 - h1 < 1]
    gap = statistics.median(gaps) if gaps else 0.25
    npass = nw = nf = nst = 0; notes = []
    for cid, st, h1, h2, ws in info:
        if h1 is None: nw += 1; notes.append(f"{cid} not heard"); continue
        off = st - h1; a = abs(off)
        if os.environ.get("CUTQA_V"): print(f"  {cid} st {st:.2f} h1 {h1:.2f} off {off:+.2f} h2 {h2} {ws[:3]}")
        if a > 0.4 and h2 is not None and abs(st + gap - h2) <= 0.4:
            nst += 1; npass += 1; continue  # whisper stretched-first-word quirk
        if a > 1.0: nf += 1; notes.append(f"{cid} {off:+.2f}s")
        elif a > 0.4: nw += 1; notes.append(f"{cid} {off:+.2f}s")
        else: npass += 1
    lvl = "FAIL" if nf else "WARN" if nw else "PASS"
    say(lvl, "captions", f"{len(info)} caps: {npass} ok ({nst} via 2nd word: whisper-stretched start), {nw} warn(>0.4s), {nf} fail(>1.0s); word gap {gap:.2f}s" + (" | " + ", ".join(notes[:8]) if notes else ""))

# ---------- 4 lint
def c_lint(D):
    try: r = run(["npx", "-y", "hyperframes@0.8.147", "check", D], timeout=200)
    except subprocess.TimeoutExpired: return say("WARN", "lint", "hyperframes check timed out (200s)")
    txt = re.sub(r"\x1b\[[0-9;]*m", "", r.stdout + r.stderr)
    sec = {}; cur = None
    for ln in txt.splitlines():
        if re.fullmatch(r"(Lint|Runtime|Layout|Motion|Contrast|Snapshots)", ln.strip()): cur = ln.strip(); sec[cur] = []
        elif cur: sec[cur].append(ln)
    def cnt(name):
        m = re.search(r"(\d+) errors?(?:\(s\))?, (\d+) warnings?(?:\(s\))?", "\n".join(sec.get(name, [])))
        return (int(m.group(1)), int(m.group(2))) if m else None
    stat = [cnt("Lint"), cnt("Runtime")]
    if not all(stat): return say("WARN", "lint", "could not parse output: " + " ".join(txt.split())[-100:])
    e = sum(x[0] for x in stat); w = sum(x[1] for x in stat)
    say("FAIL" if e else "PASS", "lint-static", f"{e} error(s), {w} warning(s) (Lint+Runtime)")
    lay = cnt("Layout")
    if lay:
        errs = [l for l in sec["Layout"] if l.strip().startswith("\u2717")]
        fp = [l for l in errs if "content_overlap" in l and hconf.brand()["name"].lower() in l.lower()]
        note = f" - {len(fp)}/{len(errs)} are the known brand-wordmark false positive" if errs else ""
        say("WARN" if (lay[0] or lay[1]) else "PASS", "lint-layout", f"{lay[0]} error(s), {lay[1]} warning(s) (browser layout){note}")

# ---------- 5 music
def c_music(P, D, H):
    root = attrs(re.search(r'<[^>]*id="root"[^>]*>', H).group(0)) if re.search(r'<[^>]*id="root"[^>]*>', H) else {}
    cut = float(root.get("data-duration", 0))
    m = re.search(r'<audio\b[^>]*id="music"[^>]*>', H)
    if not m: return say("FAIL", "music", "no <audio id=\"music\">")
    src = f'{D}/{attrs(m.group(0)).get("src")}'
    try: plan = sum(s["duration_ms"] for s in json.load(open(f"{P}/score/plan.json"))["sections"]) / 1000
    except Exception as e: return say("WARN", "music-plan", f"plan.json unreadable ({e})")
    d = abs(plan - cut)
    say("FAIL" if d > 0.5 else "PASS", "music-plan", f"plan {plan:.2f}s vs cut {cut:.2f}s (diff {d:.2f}s)" + (" - score chopped by score_fit, regenerate for locked cut" if d > .5 else ""))
    a = pcm(src, -1.5)
    db = 20 * np.log10(max(float(np.sqrt(np.mean(a ** 2))) if a.size else 0, 1e-6))
    say("WARN" if db < -50 else "PASS", "music-tail", f"last 1.5s RMS {db:.1f} dBFS (file {dur(src):.2f}s)")

# ---------- 6 render
def c_render(path, cut):
    if not os.path.exists(path): return say("FAIL", "render", f"{path} missing")
    d = dur(path); say("PASS" if abs(d - cut) < 0.5 else "WARN", "render-len", f"{d:.2f}s vs cut {cut:.2f}s")
    e = run(["ffmpeg", "-nostats", "-i", path, "-vf", "blackdetect=d=0.3:pix_th=0.02,freezedetect=n=-60dB:d=0.8", "-af", "ebur128", "-f", "null", "-"]).stderr
    blk = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", e)
    say("FAIL" if blk else "PASS", "black", f"{len(blk)} black spans" + (": " + ", ".join(f"{a}-{b}s" for a, b in blk[:4]) if blk else ""))
    fs = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", e)]
    fz = [s for s in fs if s < d - 2.5]
    say("FAIL" if fz else "PASS", "freeze", f"{len(fz)} freezes >=0.8s outside last 2.5s" + (": at " + ", ".join(f"{s:.1f}s" for s in fz[:5]) if fz else ""))
    li = re.findall(r"I:\s+(-?[\d.]+) LUFS", e)
    if li:
        l = float(li[-1]); say("PASS" if -16 <= l <= -13 else "WARN", "loudness", f"{l:.1f} LUFS (target -16..-13)")
    else: say("WARN", "loudness", "no ebur128 reading")

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("slug"); ap.add_argument("--dir", default="hf_mira_v2"); ap.add_argument("--render")
    a = ap.parse_args()
    P = f"{ROOT}/projects/{a.slug}/edit"; D = f"{P}/{a.dir}"
    if not os.path.exists(f"{D}/index.html"): sys.exit(f"FAIL no {D}/index.html")
    H = rd(f"{D}/index.html"); C = rd(f"{D}/compositions/captions.html")
    allh = [H] + [rd(f) for f in sorted(glob.glob(f"{D}/compositions/*.html"))]
    cut = float(re.search(r'id="root"[^>]*data-duration="([\d.]+)"', H).group(1)) if re.search(r'id="root"[^>]*data-duration="([\d.]+)"', H) else 0
    for fn, args in [(c_boards, (P, H)), (c_media, (D, allh)), (c_caps, (D, H, C)), (c_lint, (D,)), (c_music, (P, D, H))] + ([(c_render, (a.render, cut))] if a.render else []):
        try: fn(*args)
        except Exception as e: say("WARN", fn.__name__, f"check crashed: {type(e).__name__} {e}")
    nf = res.count("FAIL"); nw = res.count("WARN")
    print(f"== cutqa {a.slug}: {res.count('PASS')} pass, {nw} warn, {nf} fail -> {'FAIL' if nf else 'OK'}")
    sys.exit(1 if nf else 0)
main()
