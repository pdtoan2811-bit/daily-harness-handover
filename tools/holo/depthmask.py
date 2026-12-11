"""depthmask.py - foreground matte from MONOCULAR DEPTH (owner, 2026-12-07: 'a distance heatmap ... Mira, the photo and the table masked').
Depth Anything V2 small (onnx, $HARNESS_HOME/cache/depth/da2s.onnx, CPU, 0 credits). Bigger depth value = NEARER. The card lives at a virtual depth
just in front of the back wall: everything nearer than it (her, her photo, the table) is cut out and drawn in front of the card.
  depth_alpha(rgb PIL image, wall_pct=(0, .14), margin=.10, soft=.10) -> float alpha 0..1 at the image size, plus the raw depth."""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))); import hconf
import numpy as np
from PIL import Image
import onnxruntime as ort
_S = None
def _ses():
    global _S
    if _S is None: _S = ort.InferenceSession(str(hconf.DEPTH_MODEL), providers=["CPUExecutionProvider"])
    return _S
def depth(im):
    w, h = im.size; W = 518; H = int(round(h * W / w / 14)) * 14
    x = np.asarray(im.convert("RGB").resize((W, H), Image.BICUBIC), dtype=np.float32) / 255.0
    x = ((x - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]).transpose(2, 0, 1)[None].astype(np.float32)
    d = _ses().run(None, {"pixel_values": x})[0][0]
    d = (d - d.min()) / max(1e-6, d.max() - d.min())                     # 0 far .. 1 near
    return np.asarray(Image.fromarray((d * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), dtype=np.float32) / 255.0
def depth_alpha(im, wall=(0.0, 0.14), margin=0.10, soft=0.10):
    d = depth(im); h = d.shape[0]
    wd = float(np.median(d[int(h * wall[0]):int(h * wall[1])]))           # the back wall = the top band of the frame
    a = np.clip((d - (wd + margin)) / soft, 0, 1)
    return a, d, wd

def depth_alpha_rel(im, person, frac=0.45, soft=0.06):
    """threshold RELATIVE to the subject: foreground = nearer than wall + frac * (subject depth - wall depth). The subject depth is the median depth under
    `person` (a rough 0..1 matte of her). A print held at her hand is as near as she is, so it stays solid; the far wall stays out."""
    d = depth(im); h = d.shape[0]
    wd = float(np.median(d[:int(h * 0.14)])); sel = person > 0.6
    ds = float(np.median(d[sel])) if sel.any() else wd + 0.5
    thr = wd + frac * (ds - wd)
    return np.clip((d - thr) / soft, 0, 1), d, wd, ds, thr
