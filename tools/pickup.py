#!/usr/bin/env python3
"""pickup.py - splice a PICKUP take (a short Seedance re-take of one shot) into a take, picture AND sound. 
owner, 2026-12-05 "approve both pickups": Mira re-says her line with the brand respelled (the say_as spelling); her mouth is on
camera, so unlike a Wan fix (slopfix.py keeps the take's audio) the pickup's own voice and lips replace the scene.

  python3 -I tools/pickup.py SLUG TAKE SCENE PICKUP [--line "text"]
    TAKE    the take to patch (its newest -fixN is used as the base if one exists), e.g. A-r3-t4.mp4
    SCENE   scene number in takes/<TAKE>.scenes.json (slopfix.py scenes)
    PICKUP  e.g. A3-r3-t1.mp4 (transcribed first: takes/<PICKUP>.lines.json)
  -> takes/<TAKE base>-fix<n+1>.mp4. The pickup window has the scene's exact length and puts the line at the SAME offset
     inside the scene as the original line (from takes/<TAKE>.lines.json), so the neighbouring scenes keep their timing.
"""
import os, re, sys, json, glob, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
def dur(f): return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True).stdout)
def probe(f):
    o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate", "-of", "json", f], capture_output=True, text=True).stdout
    s = json.loads(o)["streams"][0]; n, d = s["r_frame_rate"].split("/"); return s["width"], s["height"], float(n) / float(d)

def main():
    a = sys.argv[1:]
    if len(a) < 4: sys.exit(__doc__)
    slug, take, scene, pick = a[0], a[1], int(a[2]), a[3]
    T = os.path.join(HERE, "..", "projects", slug, "takes"); stem = take[:-4]
    fixes = sorted(glob.glob(os.path.join(T, f"{stem}-fix*.mp4")), key=lambda f: int(re.search(r"-fix(\d+)\.mp4$", f).group(1)))
    src = fixes[-1] if fixes else os.path.join(T, take)
    out = os.path.join(T, f"{stem}-fix{(int(re.search(r'-fix(\d+)', fixes[-1]).group(1)) + 1) if fixes else 1}.mp4")
    sc = next(s for s in json.load(open(os.path.join(T, stem + ".scenes.json")))["scenes"] if s["scene"] == scene)
    sa, sb = sc["a"], sc["b"]; L = sb - sa
    pl = json.load(open(os.path.join(T, pick[:-4] + ".lines.json")))
    if not pl: sys.exit(f"no heard line in {pick}: transcribe it first (transcribe.py ... --prompt prompts/bound/g_<pickup>.md)")
    ol = [x for x in json.load(open(os.path.join(T, stem + ".lines.json"))) if sa <= (x["start"] + x["end"]) / 2 < sb]
    off = (ol[0]["start"] - sa) if ol else 0.3
    P = os.path.join(T, pick); PL = dur(P)
    # place the window from the WORD times, not the line's start: whisper stretches a segment's first word back to 0.00
    # (A3 "I" 0.00-1.00), which put the window too early and cut "store" off (2026-12-05). The first word really starts about
    # 0.25 s before it ends; centre the spoken span in the scene.
    wj = os.path.join(T, pick[:-4] + ".words.json")
    ws = [x for s in json.load(open(wj)) for x in s["words"]] if os.path.exists(wj) else []
    if ws:
        first, last = max(0.0, ws[0]["e"] - 0.25), ws[-1]["e"]
        if last - first + 0.45 > L:   # the new line is longer than the old scene: the scene grows (never clip a word;
            L = min(PL - 0.1, last - first + 0.45)   # D2 lost "ads" at a fixed length) and the take gets longer by the difference
            print(f"scene grows to {L:.2f} s to hold the whole line")
        ps = max(0.05, min(PL - L - 0.02, first - (L - (last - first)) / 2))
    else:
        ps = max(0.05, min(PL - L - 0.02, pl[0]["start"] - off))
    if (ws[-1]["e"] if ws else pl[0]["end"]) > ps + L + 0.05: print(f"WARN: the pickup line ends {pl[0]['end'] - ps - L:.2f} s after the scene; its tail is cut")
    w, h, fps = probe(src); end = dur(src)
    v = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps={fps},setsar=1,format=yuv420p"
    fc = (f"[0:v]trim=0:{sa},setpts=PTS-STARTPTS,{v}[v0];[0:a]atrim=0:{sa},asetpts=PTS-STARTPTS,aresample=48000[a0];"
          f"[1:v]trim={ps}:{ps + L},setpts=PTS-STARTPTS,{v}[v1];[1:a]atrim={ps}:{ps + L},asetpts=PTS-STARTPTS,aresample=48000[a1];"
          f"[0:v]trim={sb}:{end},setpts=PTS-STARTPTS,{v}[v2];[0:a]atrim={sb}:{end},asetpts=PTS-STARTPTS,aresample=48000[a2];"
          f"[v0][a0][v1][a1][v2][a2]concat=n=3:v=1:a=1[v][a]")
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-i", P, "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
                        "-c:v", "libx264", "-crf", "16", "-c:a", "aac", out], capture_output=True, text=True)
    if r.returncode: sys.exit(r.stderr[-600:])
    print(f"wrote {os.path.basename(out)}: scene {scene} ({sa:.2f}-{sb:.2f} s) <- {pick} {ps:.2f}-{ps + L:.2f} s (picture + sound); "
          f"length {dur(out):.2f} s (base {end:.2f})")

if __name__ == "__main__":
    main()
