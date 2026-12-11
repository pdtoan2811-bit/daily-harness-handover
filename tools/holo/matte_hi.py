#!/usr/bin/env python3
"""holo matte_hi: full-res cut-out for the DELIVERY render. Re-uses the masks matte.py already wrote (OUT_DIR/matte_<name>/m*.png, 720x1280, resolution independent),
upsamples them to the take's own size (1080x1920) and multiplies them with the ORIGINAL take frames -> OUT_DIR/fg_<name>_hi.webm (VP9 + alpha, same 24 fps / frame order as matte.py). No model run.
  $HARNESS_HOME/venvs/rembg/bin/python tools/holo/matte_hi.py TAKE.mp4 OUT_DIR --t0 0 --dur 2.96 --name B8"""
import argparse, glob, os, shutil, subprocess
import numpy as np
from PIL import Image
ap = argparse.ArgumentParser(); ap.add_argument('take'); ap.add_argument('out'); ap.add_argument('--t0', type=float, default=0); ap.add_argument('--dur', type=float, required=True); ap.add_argument('--name', required=True); ap.add_argument('--fps', type=int, default=24)
a = ap.parse_args(); W, H = 1080, 1920; tmp = f'/tmp/holomatte_hi_{a.name}'; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp + '/px'); os.makedirs(tmp + '/rgba')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(a.t0), '-t', str(a.dur), '-i', a.take, '-vf', f'fps={a.fps},scale={W}:{H}:flags=lanczos', tmp + '/px/f%04d.png'], check=True)
ms = sorted(glob.glob(f'{a.out}/matte_{a.name}/m*.png')); n = len(glob.glob(tmp + '/px/*.png'))
assert ms and abs(len(ms) - n) <= 1, f'mask frames {len(ms)} vs take frames {n}: re-run matte first'
for i in range(min(n, len(ms))):
    m = Image.open(ms[i]).convert('L').resize((W, H), Image.BICUBIC); px = np.asarray(Image.open(tmp + f'/px/f{i+1:04d}.png').convert('RGB'))
    Image.fromarray(np.dstack([px, np.asarray(m)]), 'RGBA').save(tmp + f'/rgba/f{i+1:04d}.png')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(a.fps), '-i', tmp + '/rgba/f%04d.png', '-c:v', 'libvpx-vp9', '-pix_fmt', 'yuva420p', '-crf', '12', '-b:v', '0', '-auto-alt-ref', '0', f'{a.out}/fg_{a.name}_hi.webm'], check=True)
shutil.rmtree(tmp, ignore_errors=True); print('matte_hi', a.name, n, 'frames ->', f'{a.out}/fg_{a.name}_hi.webm')
