#!/usr/bin/env python3
"""holo matte: per-frame FOREGROUND matte of a take window, so a coded cutscene can play BEHIND the people (2026-12-10, the owner: "cutscene masked with depth mask so the owner
and the Ledger are up front, it shows then vanishes"). Offline, 0 credits. Run with the rembg venv ($HARNESS_HOME/venvs/rembg: rembg, onnxruntime, scipy, pillow):
  $HARNESS_HOME/venvs/rembg/bin/python tools/holo/matte.py TAKE.mp4 OUT_DIR --t0 0 --dur 2.96 --name B8 --video REVIEW720.mp4 [--depth 0.12] [--general] [--cabinet]
Method: u2net_human_seg (person) [+ isnet-general-use for held props with --general] [+ Depth-Anything-V2-small $HARNESS_HOME/cache/depth/da2s.onnx: things NEARER than the back wall by --depth, limited to a
band around the person matte so the cabinet/wall never joins], [+ --cabinet: the machine/prop in the scene, 2026-12-10 'the machine in the scene too': everything that is NOT the teal back wall and touches the left frame edge (the brass-and-wood Ledger cabinet; colour test per frame, so it follows camera drift), eroded 1 px, capped at x<0.6W, UNIONed into the person matte] firmed (0.12..0.88), temporally smoothed 0.65/0.35, feathered 1 px.
Writes OUT_DIR/matte_<name>/m0001.png.. (8-bit grey, 720x1280, white = in front) and OUT_DIR/fg_<name>.webm (VP9 + alpha, the review-video pixels x matte, 720x1280, 24 fps)."""
import argparse, glob, os, shutil, subprocess, sys
import numpy as np
from PIL import Image
ap = argparse.ArgumentParser(); ap.add_argument('take'); ap.add_argument('out'); ap.add_argument('--t0', type=float, default=0); ap.add_argument('--dur', type=float, required=True)
ap.add_argument('--name', required=True); ap.add_argument('--video', help='the 720p review video whose pixels the cut-out carries (default: the take itself scaled)'); ap.add_argument('--depth', type=float); ap.add_argument('--general', action='store_true'); ap.add_argument('--cabinet', action='store_true')
ap.add_argument('--fps', type=int, default=24); ap.add_argument('--band', type=int, default=90, help='px (720p) the depth matte may extend beyond the person matte')
a = ap.parse_args()
from rembg import remove, new_session
from scipy import ndimage as ndi
def cabinet_matte(sm, xcap=0.6):
    """non-teal-wall pixels connected to the left frame edge = the real cabinet/machine (soft 0..1)"""
    im = np.asarray(sm, dtype=np.float32); R, G, B = im[..., 0], im[..., 1], im[..., 2]
    teal = ndi.binary_opening((G > R + 10) & (B > R + 6), iterations=2)
    lab, n = ndi.label(~teal); seeds = set(np.unique(lab[:, :3])) - {0}
    cab = ndi.binary_fill_holes(ndi.binary_closing(np.isin(lab, list(seeds)), iterations=4))
    cab = ndi.binary_erosion(cab, iterations=1); cab[:, int(xcap * cab.shape[1]):] = False
    return cab.astype(np.float32)
W, H = 720, 1280; tmp = f'/tmp/holomatte_{a.name}'; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp + '/in'); os.makedirs(tmp + '/px')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(a.t0), '-t', str(a.dur), '-i', a.take, '-vf', f'fps={a.fps}', tmp + '/in/f%04d.png'], check=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(a.t0), '-t', str(a.dur), '-i', a.video or a.take, '-vf', f'fps={a.fps},scale={W}:{H}', tmp + '/px/f%04d.png'], check=True)
ses = new_session('u2net_human_seg'); ses2 = new_session('isnet-general-use') if a.general else None
if a.depth is not None: sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import depthmask
od = f'{a.out}/matte_{a.name}'; shutil.rmtree(od, ignore_errors=True); os.makedirs(od); os.makedirs(tmp + '/rgba'); prev = None; fs = sorted(glob.glob(tmp + '/in/*.png'))
for i, f in enumerate(fs):
    im = Image.open(f).convert('RGB'); sm = im.resize((W, H), Image.BICUBIC)
    m = np.asarray(remove(sm, session=ses, only_mask=True), dtype=np.float32) / 255
    if ses2 is not None: m = np.maximum(m, np.asarray(remove(sm, session=ses2, only_mask=True), dtype=np.float32) / 255)
    if a.cabinet:
        m = np.maximum(m, cabinet_matte(sm))
    if a.depth is not None:
        da = depthmask.depth_alpha(sm, margin=a.depth)[0]; near = ndi.binary_dilation(m > 0.5, iterations=a.band)
        m = np.maximum(m, da * near)
    m = np.clip((m - 0.12) / 0.76, 0, 1); m = ndi.binary_fill_holes(m > 0.5) * 1.0 * (m > 0.02) + m * (1 - (ndi.binary_fill_holes(m > 0.5) & (m <= 0.5)))   # no see-through holes inside the body
    m = np.clip(m, 0, 1)
    if prev is not None: m = 0.65 * m + 0.35 * prev
    prev = m; m = ndi.gaussian_filter(m, 0.8)
    Image.fromarray((m * 255).astype(np.uint8), 'L').save(f'{od}/m{i+1:04d}.png')
    px = np.asarray(Image.open(tmp + f'/px/f{i+1:04d}.png').convert('RGB')); Image.fromarray(np.dstack([px, (m * 255).astype(np.uint8)]), 'RGBA').save(tmp + f'/rgba/f{i+1:04d}.png')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(a.fps), '-i', tmp + '/rgba/f%04d.png', '-c:v', 'libvpx-vp9', '-pix_fmt', 'yuva420p', '-b:v', '2M', '-auto-alt-ref', '0', f'{a.out}/fg_{a.name}.webm'], check=True)
print('matte', a.name, len(fs), 'frames ->', od, f'{a.out}/fg_{a.name}.webm')
