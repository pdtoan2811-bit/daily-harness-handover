#!/usr/bin/env python3
"""slopfix.py - repair ONE bad shot inside a generated take with Wan 3.0, without regenerating the take.
owner, 2026-12-05 (Studio notes on The Interrogation): "slop - fix it with wan 3.0 for cheap - and we should have a skill to
try fix slop with wan 3.0 + a way to detect scene by frame pixel diff to fix without re gen the whole thing".

  python3 -I tools/slopfix.py SLUG scenes TAKE                   free: find the shots by frame pixel difference
        -> takes/<TAKE>.scenes.json + takes/<TAKE>.scenes.jpg (first / middle / last frame of every scene, numbered)
  python3 -I tools/slopfix.py SLUG plan                          free: price every job in takes/fix/plan.json (hfgen cost)
  python3 -I tools/slopfix.py SLUG run --yes                     spends: run plan.json (frame edits, then Wan), in parallel
  python3 -I tools/slopfix.py SLUG plan|run ... --only B-r3-t1.mp4:3     one job only (try one scene before the batch)
  python3 -I tools/slopfix.py SLUG compare [--port 8772]         free: BEFORE / AFTER page for every fixed scene (the original
        scene beside its fix, looped, same speed as the splice) on http://127.0.0.1:8772 (owner, 2026-12-05)
  python3 -I tools/slopfix.py SLUG splice TAKE                   free: write takes/<TAKE>-fix<n>.mp4 = the take with every
        fixed scene's PICTURE replaced (fit to the scene's exact length); the take's own AUDIO is kept (in-take voices stay).
        autocut.py picks the newest <G>-*-t*.mp4, so the fixed take is used on the next rebuild.

takes/fix/plan.json: [{"take": "B-r3-t1.mp4", "scene": 3, "why": "photo shows a bridge, must be the ad wall",
   "edit": {"first": "...prompt to correct the first frame...", "last": "...", "refs": ["assets/props/props.png"]},   (optional)
   "first_from": "scene_first" | "<png path>", "last_from": "scene_last" | "<png path>" | null,  (null = image-to-video)
   "raccord": "what must match the shots either side" | {"first": "...", "last": "..."},   (optional, added to the frame edits)
   "prompt": "what happens in the shot, ONE continuous shot, the camera move", "duration": 2}]
Frame edits: gpt_image_2_6 (1k, 9:16) with the frame + refs as image references. Video: wan3_0 480p, 9:16, no audio,
--start-image / --end-image. Needs projects/SLUG/gate-wanfix.md starting with GO and the owner's OK (count, model, credits).
Pixel-diff detector: frames at 12 fps, 72x128 gray, mean absolute difference between neighbours; a cut is a frame whose
difference is > K x the take's median and > 12 (K = 4; --k to tune). Wan's minimum is 2 s; the splice fits it to the scene."""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import hconf
import os, sys, json, glob, subprocess, shutil, statistics
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); HF = str(hconf.HFGEN)
sys.path.insert(0, HERE)
import imggen
a = sys.argv[1:]
if len(a) < 2: sys.exit(__doc__)
slug, cmd = a[0], a[1]; P = os.path.join(HERE, "..", "projects", slug); T = os.path.join(P, "takes"); FX = os.path.join(T, "fix")
IMG_BACKEND = a[a.index("--backend") + 1] if "--backend" in a else imggen.DEFAULT_BACKEND
IMG_FORCE = "--force" in a
os.makedirs(FX, exist_ok=True)
def dur(f): return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True).stdout)
def frame(v, t, out): subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(0, t):.3f}", "-i", v, "-frames:v", "1", out], check=True); return out

def scenes(take, k=4.0):
    # FPS 24 = the takes' own rate. At 12 fps a cut could be stamped up to 1/12 s late, so the "last frame" of a scene
    # was really the NEXT shot's first frame and Wan ended on the wrong picture (raccord broke on B s3, owner, 2026-12-05).
    v = os.path.join(T, take); W, H, FPS = 72, 128, 24
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", v, "-vf", f"fps={FPS},scale={W}:{H},format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
    n = len(raw) // (W * H); fr = [raw[i * W * H:(i + 1) * W * H] for i in range(n)]
    def md(i, j): return sum(abs(x - y) for x, y in zip(fr[i], fr[j])) / (W * H)
    # detect on 2-frame steps (the tuned 12 fps sensitivity), then stamp the cut on the exact 24 fps frame
    diff = [md(i, i - 2) for i in range(2, n)]
    med = statistics.median(diff) or 1
    cuts = []
    for i, d in enumerate(diff):
        if d > max(k * med, 12):
            f = i + 2; f = f if md(f, f - 1) >= md(f - 1, f - 2) else f - 1
            cuts.append(round(f / FPS, 3))
    cuts = [c for j, c in enumerate(cuts) if not j or c - cuts[j - 1] > 0.4]   # one cut per transition
    D = dur(v); edges = [0.0] + cuts + [D]
    sc = [dict(scene=i + 1, a=edges[i], b=edges[i + 1], len=round(edges[i + 1] - edges[i], 3)) for i in range(len(edges) - 1)]
    json.dump(dict(take=take, median_diff=round(med, 2), k=k, scenes=sc), open(v[:-4] + ".scenes.json", "w"), indent=1)
    # contact sheet: one row per scene, first / middle / last
    tmp = os.path.join(FX, "_sheet"); os.makedirs(tmp, exist_ok=True); tiles = []
    for s in sc:
        for j, t in enumerate((s["a"] + 0.05, (s["a"] + s["b"]) / 2, s["b"] - 0.08)):
            o = os.path.join(tmp, f"{s['scene']:02d}_{j}.png"); frame(v, t, o); tiles.append(o)
    from PIL import Image, ImageDraw, ImageFont
    ims = [Image.open(x).convert("RGB").resize((180, 320)) for x in tiles]
    sheet = Image.new("RGB", (3 * 190 + 70, len(sc) * 330 + 10), (240, 240, 236)); d = ImageDraw.Draw(sheet)
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
    for i, s in enumerate(sc):
        d.text((8, i * 330 + 20), str(s["scene"]), fill=(0, 0, 0), font=f); d.text((4, i * 330 + 52), f'{s["a"]:.2f}', fill=(80, 80, 80))
        for j in range(3): sheet.paste(ims[i * 3 + j], (60 + j * 190, i * 330 + 5))
    sheet.save(v[:-4] + ".scenes.jpg", quality=80); shutil.rmtree(tmp)
    for s in sc: print(f'scene {s["scene"]}: {s["a"]:.2f}-{s["b"]:.2f} s ({s["len"]:.2f})')
    print("sheet:", v[:-4] + ".scenes.jpg")

def load_scene(take, n):
    j = json.load(open(os.path.join(T, take)[:-4] + ".scenes.json")); return next(s for s in j["scenes"] if s["scene"] == n)

def job_files(j):
    tag = f'{j["take"][:-4]}_s{j["scene"]}' + ("_ext" if j.get("extend") else ""); return tag, os.path.join(FX, tag + "_first.png"), os.path.join(FX, tag + "_last.png")

def raccord(v, s, f0, f1, tag="x", cont=False, skip_last=False):
    """Both keyframes must belong to THIS scene: each must look more like the scene's middle frame than like the
    neighbouring shot's frame. Stops the run (no spend) if a keyframe was taken across a cut."""
    from PIL import Image, ImageChops, ImageStat
    def g(p): return Image.open(p).convert("L").resize((72, 128))
    def d(x, y): return ImageStat.Stat(ImageChops.difference(x, y)).mean[0]
    mid = g(frame(v, (s["a"] + s["b"]) / 2, os.path.join(FX, f"_{tag}_mid.png"))); D = dur(v); bad = []
    if s["b"] < D - 0.1 and not skip_last:   # a job that brings its OWN last frame (last_from = a png) is not ending on this scene's frame
        nxt = g(frame(v, s["b"] + 0.05, os.path.join(FX, f"_{tag}_nxt.png")))
        if d(g(f1), nxt) < d(g(f1), mid): bad.append("last frame looks like the NEXT shot")
    # "continuous": true in the job = the detector split ONE camera move (a tilt) in two; the previous "shot" is the
    # same shot, so the first-frame check would always fail (D-r3-t1 scene 6->7, 2026-12-05)
    if s["a"] > 0.1 and not cont:
        prv = g(frame(v, s["a"] - 0.08, os.path.join(FX, f"_{tag}_prv.png")))
        if d(g(f0), prv) < d(g(f0), mid): bad.append("first frame looks like the PREVIOUS shot")
    for p in ("_mid.png", "_nxt.png", "_prv.png"):
        q = os.path.join(FX, f"_{tag}{p}")
        if os.path.exists(q): os.remove(q)
    if bad: sys.exit(f"RACCORD {os.path.basename(v)} scene {s['scene']}: " + "; ".join(bad) + " -> rerun `scenes`, check the sheet")

def neighbour(j, s, side):
    """The previous shot's last frame, for the FIRST frame edit only (what the shot inherits). The next shot is not used:
    it shows a later state (photo 2 already in) and would leak into this frame. Its fixed keyframe wins if one exists."""
    if side != "first": return None
    sc = json.load(open(os.path.join(T, j["take"])[:-4] + ".scenes.json"))["scenes"]; n = s["scene"] + (-1 if side == "first" else 1)
    if not any(x["scene"] == n for x in sc): return None
    fixed = os.path.join(FX, f'{j["take"][:-4]}_s{n}_{"last" if side == "first" else "first"}_edit.png')
    if os.path.exists(fixed): return fixed
    x = next(x for x in sc if x["scene"] == n); out = os.path.join(FX, f'{j["take"][:-4]}_s{n}_{"last" if side == "first" else "first"}.png')
    return frame(os.path.join(T, j["take"]), x["b"] - 0.08 if side == "first" else x["a"] + 0.05, out)

def hf(args, spend, out=None, mx="4", tag=""):
    c = ["node", HF, "create" if spend else "cost", *args]
    if spend: c += ["--yes", "--max", mx, "--out", out, "--tag", tag]
    r = subprocess.run(c, capture_output=True, text=True); return r

def run_job(j, spend):
    s = load_scene(j["take"], j["scene"]); v = os.path.join(T, j["take"]); tag, f0, f1 = job_files(j); log = []
    frame(v, s["a"] + 0.05, f0); frame(v, s["b"] - 0.08, f1)
    # a job uses ONLY frame edits it makes itself: an _edit.png left by an EARLIER job on the same scene was picked up and
    # Wan started from the old over-the-shoulder frame (D s2, 2026-12-05, 3 cr wasted). Old edits move to _rejected/.
    for side, f in (("first", f0), ("last", f1)):
        old = f.replace(".png", "_edit.png")
        if os.path.exists(old) and not (j.get("edit") or {}).get(side) and spend:
            os.makedirs(os.path.join(FX, "_rejected"), exist_ok=True); shutil.move(old, os.path.join(FX, "_rejected", os.path.basename(old)))
    raccord(v, s, f0, f1, tag, j.get("continuous", False), skip_last=j.get("last_from") not in (None, "scene_last"))
    for side, f in (("first", f0), ("last", f1)):
        e = (j.get("edit") or {}).get(side)
        if not e: continue
        # RACCORD on the generated frame (owner, 2026-12-05: "we do gen frame anyway so can we fix on the gen frame"):
        # the frame edit also restores continuity, from the job's "raccord" text + the neighbouring shot as a reference
        # (its fixed keyframe if one exists, else the take's own frame across the cut).
        nb = neighbour(j, s, side)
        refs = [f] + [os.path.join(P, r) for r in (j["edit"].get("refs") or [])] + ([nb] if nb else [])
        rc = j.get("raccord", {}).get(side) if isinstance(j.get("raccord"), dict) else j.get("raccord")
        txt = e + (" CONTINUITY: " + rc if rc else "") + (" The LAST reference image is the neighbouring shot: every prop it shows on the table stays where it is, same hands, same sleeves, same lamp and light." if nb else "")
        full_prompt = txt + " Keep everything else in the frame exactly as it is: same framing, people, light and colours. Photoreal."
        dst_edit = f.replace(".png", "_edit.png")
        ok, emsg = imggen.generate(
            prompt=full_prompt, dst=dst_edit, aspect="9:16", refs=refs, backend=IMG_BACKEND,
            model="gpt_image_2_6", res="1k", tag=f"{slug}-edit-{tag}-{side}", slug=slug,
            project_dir=P, cost=(not spend), max_cr="2", force=IMG_FORCE, skip_quota_check=True,
        )
        log.append(f"edit {side} [{IMG_BACKEND}]: {emsg[:120]}")
        if spend and not ok:
            return f"{tag}: STOPPED before Wan, the {side} frame edit failed: " + " | ".join(log)
    start = f0.replace(".png", "_edit.png") if os.path.exists(f0.replace(".png", "_edit.png")) else f0
    end = f1.replace(".png", "_edit.png") if os.path.exists(f1.replace(".png", "_edit.png")) else f1
    if j.get("first_from") not in (None, "scene_first"): start = os.path.join(P, j["first_from"])
    if j.get("extend"): start, end = (f1.replace(".png", "_edit.png") if os.path.exists(f1.replace(".png", "_edit.png")) else f1), None   # EXTEND: carry on from the last frame
    if j.get("last_from") is None and "last_from" in j: end = None
    elif j.get("last_from") not in (None, "scene_last"): end = os.path.join(P, j["last_from"])
    args = ["wan3_0", "--prompt", j["prompt"] + " Photoreal, one continuous shot, no cuts, no text, no music.", "--duration", str(j.get("duration", 2)),
            "--resolution", "480p", "--generate_audio", "true" if j.get("audio") else "false", "--aspect_ratio", "9:16", "--start-image", start] + (["--end-image", end] if end else [])
    # "audio": true = Wan SPEAKS the line in the prompt with its own lip-synced voice (owner, 2026-12-05 v23 "still posture so
    # cringe": a new on-camera performance needs its own mouth). Splice it with tools/pickup.py (picture AND sound), or with
    # splice (the take's voice, mouth off-sync).
    out = os.path.join(FX, f"_w_{tag}"); r = hf(args, spend, out, "4", f"{slug}-wanfix-{tag}")
    log.append("wan: " + (r.stdout + r.stderr).strip().splitlines()[-1][:120])
    if spend:
        got = glob.glob(os.path.join(out, "*.mp4"))
        if got: shutil.move(got[0], os.path.join(FX, tag + ".mp4"))
        shutil.rmtree(out, ignore_errors=True); log.append("-> " + (tag + ".mp4" if got else "FAILED"))
    return f'{tag} ({j.get("why", "")[:50]}): ' + " | ".join(log)

def splice(take):
    v = os.path.join(T, take); sc = json.load(open(v[:-4] + ".scenes.json"))["scenes"]; parts = []; tmp = os.path.join(FX, "_splice"); os.makedirs(tmp, exist_ok=True)
    for s in sc:
        fx = os.path.join(FX, f'{take[:-4]}_s{s["scene"]}.mp4'); o = os.path.join(tmp, f'{s["scene"]:02d}.mp4')
        if os.path.exists(fx):   # fit the Wan clip to the scene length (speed change), picture only
            k = s["len"] / dur(fx)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", fx, "-vf", f"setpts={k:.5f}*PTS,fps=24,scale=-2:854:flags=lanczos,crop=480:854", "-an", "-t", f'{s["len"]:.3f}', "-c:v", "libx264", "-pix_fmt", "yuv420p", o], check=True)
        else:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f'{s["a"]:.3f}', "-i", v, "-t", f'{s["len"]:.3f}', "-vf", "fps=24,scale=-2:854,crop=480:854", "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", o], check=True)
        parts.append(o)
        ext = os.path.join(FX, f'{take[:-4]}_s{s["scene"]}_ext.mp4')   # EXTEND job (owner, 2026-12-05 "cut too soon"): appended whole
        if os.path.exists(ext):
            oe = os.path.join(tmp, f'{s["scene"]:02d}_ext.mp4')
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ext, "-vf", "fps=24,scale=-2:854:flags=lanczos,crop=480:854", "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", oe], check=True)
            parts.append(oe)
    lst = os.path.join(tmp, "list.txt"); open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    n = len(glob.glob(v[:-4] + "-fix*.mp4")) + 1; out = v[:-4] + f"-fix{n}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", v, "-filter_complex", "[1:a]apad[pa]", "-map", "0:v", "-map", "[pa]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", out], check=True)
    shutil.rmtree(tmp); print("wrote", out, f"({sum(1 for s in sc if os.path.exists(os.path.join(FX, take[:-4] + '_s' + str(s['scene']) + '.mp4')))} scene(s) replaced, original audio kept)")

if cmd == "scenes": scenes(a[2], float(a[a.index("--k") + 1]) if "--k" in a else 4.0)
elif cmd in ("plan", "run"):
    spend = cmd == "run"
    if spend:
        if "--yes" not in a: sys.exit("refused: --yes only after the owner approved count, model, credits")
        g = os.path.join(P, "gate-wanfix.md")
        if not os.path.exists(g) or not open(g).read().lstrip().startswith("GO"): sys.exit("refused: gate-wanfix.md must start with GO")
    jobs = json.load(open(os.path.join(FX, "plan.json")))
    if "--only" in a:
        tk, sn = a[a.index("--only") + 1].rsplit(":", 1); jobs = [j for j in jobs if j["take"] == tk and j["scene"] == int(sn)]
    with ThreadPoolExecutor(max(1, min(8, len(jobs)))) as ex:
        for m in ex.map(lambda j: run_job(j, spend), jobs): print(m, flush=True)
elif cmd == "splice": splice(a[2])
elif cmd == "compare":
    port = int(a[a.index("--port") + 1]) if "--port" in a else 8772; CMP = os.path.join(FX, "compare"); os.makedirs(CMP, exist_ok=True)
    jobs = json.load(open(os.path.join(FX, "plan.json"))); cards = []
    for j in jobs:
        tag = f'{j["take"][:-4]}_s{j["scene"]}'; fx = os.path.join(FX, tag + ".mp4")
        if not os.path.exists(fx): continue
        s = load_scene(j["take"], j["scene"]); v = os.path.join(T, j["take"])
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f'{s["a"]:.3f}', "-i", v, "-t", f'{s["len"]:.3f}', "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", os.path.join(CMP, tag + "_before.mp4")], check=True)
        k = s["len"] / dur(fx)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", fx, "-ss", f'{s["a"]:.3f}', "-t", f'{s["len"]:.3f}', "-i", v, "-filter_complex", f"[0:v]setpts={k:.5f}*PTS,fps=24,scale=-2:854,crop=480:854[v]", "-map", "[v]", "-map", "1:a?", "-t", f'{s["len"]:.3f}', "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", os.path.join(CMP, tag + "_after.mp4")], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", fx, "-c:v", "libx264", "-pix_fmt", "yuv420p", os.path.join(CMP, tag + "_raw.mp4")], check=True)
        ed = [os.path.basename(x) for x in sorted(glob.glob(os.path.join(FX, tag + "_*_edit.png")))]
        for e in ed: shutil.copy(os.path.join(FX, e), os.path.join(CMP, e))
        cards.append(f'''<section><h2>{j["take"][0]} · scene {j["scene"]} <small>{s["a"]:.2f}-{s["b"]:.2f} s</small></h2><p class=why>{j.get("why","")}</p>
<div class=row><figure><video src="{tag}_before.mp4" autoplay loop muted playsinline controls></video><figcaption>Before (the take)</figcaption></figure>
<figure><video src="{tag}_after.mp4" autoplay loop muted playsinline controls></video><figcaption>After (in the cut, fit to {s["len"]:.2f} s, take audio)</figcaption></figure>
<figure><video src="{tag}_raw.mp4" autoplay loop muted playsinline controls></video><figcaption>Wan clip, full {dur(fx):.1f} s</figcaption></figure>
{"".join(f'<figure><img src="{e}"><figcaption>{e.split("_")[-2]} frame, edited</figcaption></figure>' for e in ed)}</div><p class=pr>{j["prompt"]}</p></section>''')
    open(os.path.join(CMP, "index.html"), "w").write(f'''<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Slop fix · {slug}</title>
<style>body{{margin:0;padding:28px;background:#f6f6f3;font:16px/1.5 Inter,system-ui,sans-serif;color:#14201c}}h1{{font-weight:500;font-size:28px;margin:0 0 6px}}h2{{font-weight:500;font-size:20px;margin:0}}h2 small{{color:#6b6f6c;font-size:13px}}
section{{background:#fff;border:1px solid #e3e3dd;border-radius:16px;padding:20px;margin:20px 0}}.row{{display:flex;gap:14px;flex-wrap:wrap;margin-top:12px}}figure{{margin:0;width:240px}}video,img{{width:240px;border-radius:12px;background:#000;display:block}}figcaption{{font-size:12px;color:#6b6f6c;margin-top:6px}}.why{{color:#c4452f;margin:4px 0 0}}.pr{{font-size:12px;color:#6b6f6c;max-width:900px}}</style>
<h1>Slop fix · before / after</h1><p>{slug} · tools/slopfix.py · {len(cards)} scene(s). Press play on "After" for the take's voice.</p>{"".join(cards) or "<p>No fixed scenes yet.</p>"}''')
    print(f"compare page: {len(cards)} scene(s) -> http://127.0.0.1:{port}/")
    if "--serve" in a:
        subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1", "--directory", CMP], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
else: sys.exit(__doc__)
