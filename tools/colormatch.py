#!/usr/bin/env python3
"""colormatch.py SRC a b REF a b -> the ffmpeg lutrgb filter that gives SRC (seconds a-b) the per-channel mean/std of REF. For Wan clips spliced into Seedance takes (LESSONS 2026-12-05)."""
import sys, subprocess, numpy as np
def stats(f, a, b, n=8):
    px = []
    for k in range(n):
        t = a + (b - a) * (k + .5) / n
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", f, "-frames:v", "1", "-vf", "scale=120:214", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        px.append(np.frombuffer(raw, np.uint8).reshape(-1, 3).astype(float))
    p = np.concatenate(px); return p.mean(0), p.std(0)
ms, ss = stats(sys.argv[1], float(sys.argv[2]), float(sys.argv[3]))
mt, st = stats(sys.argv[4], float(sys.argv[5]), float(sys.argv[6]))
print("src mean", ms.round(1), "std", ss.round(1)); print("ref mean", mt.round(1), "std", st.round(1))
k = st / ss; o = mt - ms * k
expr = [f"clip(val*{k[i]:.4f}+{o[i]:.2f},0,255)" for i in range(3)]
print(f"lutrgb=r='{expr[0]}':g='{expr[1]}':b='{expr[2]}'")
