#!/usr/bin/env python3
"""holo track engine (needs cv2+numpy: run via `holo.py track`, which picks $HARNESS_HOME/venvs/cv/bin/python).
python track.py PROJECT_DIR TAKES_DIR   reads PROJECT_DIR/anchors.json, writes PROJECT_DIR/track.json + drift.json.
Two modes per shot:
  object  the tracked thing IS the moving object (a Ledger in a hand): LK flow on features in a rim around its quad (original track_vfx method), no static anchors.
  static  the thing is fixed in the room (a cabinet): camera motion estimated ONLY from features inside hand-set static boxes (lamp, door, cornice, brass frame),
          boxes warped with the camera, foreground (people, capes, hands, paper, moving window) excluded, forward-backward flow check + RANSAC homography; the
          same global motion carries the pane's quad. The object-mode track is computed as a baseline and the better one (lower mean residual against two
          independently template-matched static points) is kept. Why: a person crossing the cabinet front dragged the old pane (S14: 82 px).
anchors.json shot keys: mode, sim (static: 1 = similarity fit instead of homography), take, f0, f1, q (TL TR BR BL, full-res), pw, ph, pane [x0,y0,x1,y1], allow [[x0,y0,x1,y1]..], deny, pt, pt2, dil, aff."""
import cv2, numpy as np, json, subprocess, sys, pathlib
PROJ = pathlib.Path(sys.argv[1]); TAKES = pathlib.Path(sys.argv[2]); CFG = json.load(open(PROJ / 'anchors.json')); FPS = CFG.get('fps', 25)
FILES = json.load(open(PROJ / 'holo-map.json'))['take_files']
def frames(take, f0, f1):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(TAKES / FILES[take]), '-vf', 'format=gray', '-f', 'rawvideo', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, 1920, 1080)[f0:f1+1]
def poly(b): x0, y0, x1, y1 = b; return np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], np.float32)
def object_track(g, q, dil, aff):
    n = len(g); Q = [np.array(q, np.float32)]
    for i in range(n-1):
        m = np.zeros((1920, 1080), np.uint8); cv2.fillConvexPoly(m, Q[-1].astype(np.int32), 255)
        if dil: m = cv2.dilate(m, np.ones((dil, dil), np.uint8))
        p0 = cv2.goodFeaturesToTrack(g[i], 400, 0.005, 4, mask=m)
        p1, st, _ = cv2.calcOpticalFlowPyrLK(g[i], g[i+1], p0, None, winSize=(25, 25), maxLevel=4); ok = st.ravel() == 1; a, b = p0[ok], p1[ok]; H = None
        if len(a) >= 6 and aff == 2:   # aff 2 = pure translation (median flow): a pane several box-widths away must not inherit the small rotation/scale noise of a tiny tracked patch
            dx, dy = np.median((b-a).reshape(-1, 2), axis=0); H = np.array([[1, 0, dx], [0, 1, dy], [0, 0, 1]], np.float64)
        elif len(a) >= 12 and not aff:
            H, inl = cv2.findHomography(a, b, cv2.RANSAC, 1.5)
            if H is not None and inl.sum() < 10: H = None
        if H is None:
            A, _ = cv2.estimateAffinePartial2D(a, b, method=cv2.RANSAC); H = np.vstack([A, [0, 0, 1]]) if A is not None else np.eye(3)
        Q.append(cv2.perspectiveTransform(Q[-1].reshape(-1, 1, 2), H).reshape(4, 2))
    return np.array(Q)
def static_track(g, s):
    n = len(g); Hc = np.eye(3); Hs = [np.eye(3)]; ninl = []
    def mask(Hc):
        m = np.zeros((1920, 1080), np.uint8)
        for b in s['allow']: cv2.fillConvexPoly(m, cv2.perspectiveTransform(poly(b).reshape(-1, 1, 2), Hc).reshape(-1, 2).astype(np.int32), 255)
        for b in s.get('deny', []): cv2.fillConvexPoly(m, cv2.perspectiveTransform(poly(b).reshape(-1, 1, 2), Hc).reshape(-1, 2).astype(np.int32), 0)
        return m
    for i in range(n-1):
        p0 = cv2.goodFeaturesToTrack(g[i], 600, 0.004, 5, mask=mask(Hc))
        if p0 is None or len(p0) < 12: Hs.append(Hs[-1]); ninl.append(0); continue
        p1, st, _ = cv2.calcOpticalFlowPyrLK(g[i], g[i+1], p0, None, winSize=(31, 31), maxLevel=4)
        pb, st2, _ = cv2.calcOpticalFlowPyrLK(g[i+1], g[i], p1, None, winSize=(31, 31), maxLevel=4)
        ok = (st.ravel() == 1) & (st2.ravel() == 1) & (np.linalg.norm(pb-p0, axis=2).ravel() < 0.8); a, b = p0[ok], p1[ok]; H = None
        if len(a) >= 12 and s.get('sim'):   # 'sim': 1 = similarity (rotation+scale+translation) only: far more stable than a homography when the static boxes sit to one side of the pane (extrapolation)
            A, inl = cv2.estimateAffinePartial2D(a, b, method=cv2.RANSAC, ransacReprojThreshold=1.5)
            if A is not None and inl.sum() >= 10: H = np.vstack([A, [0, 0, 1]]); ninl.append(int(inl.sum()))
        elif len(a) >= 12:
            H, inl = cv2.findHomography(a, b, cv2.RANSAC, 1.2)
            if H is None or inl.sum() < 10: H = None
            else: ninl.append(int(inl.sum()))
        if H is None:
            A, _ = cv2.estimateAffinePartial2D(a, b, method=cv2.RANSAC) if len(a) >= 3 else (None, None)
            H = np.vstack([A, [0, 0, 1]]) if A is not None else np.eye(3); ninl.append(-1)
        Hc = H @ Hc; Hs.append(Hc.copy())
    Q = np.array([cv2.perspectiveTransform(np.array(s['q'], np.float32).reshape(-1, 1, 2), H).reshape(4, 2) for H in Hs]); return Q, ninl
def match_path(g, pt, half=30, search=45):
    x, y = pt; tpl = g[0][y-half:y+half+1, x-half:x+half+1]; out = [(float(x), float(y))]; cx, cy = x, y
    for i in range(1, len(g)):
        x0, y0 = max(0, int(cx)-half-search), max(0, int(cy)-half-search); win = g[i][y0:int(cy)+half+search+1, x0:int(cx)+half+search+1]
        r = cv2.matchTemplate(win, tpl, cv2.TM_CCOEFF_NORMED); _, _, _, ml = cv2.minMaxLoc(r); cx, cy = x0+ml[0]+half, y0+ml[1]+half; out.append((float(cx), float(cy)))
    return np.array(out)
def carry(pt, Q):
    return np.array([cv2.perspectiveTransform(np.array([[pt]], np.float32), cv2.getPerspectiveTransform(Q[0].astype(np.float32), Q[i].astype(np.float32)))[0, 0] for i in range(len(Q))])
def smooth(Q, KS=5): n = len(Q); pad = np.pad(Q, ((KS//2, KS//2), (0, 0), (0, 0)), mode='edge'); return np.stack([pad[i:i+n] for i in range(KS)]).mean(0)
def decorate(Qs, s):
    pw, ph = s['pw'], s['ph']; plane = np.array([[0, 0], [pw, 0], [pw, ph], [0, ph]], np.float32); x0, y0, x1, y1 = s['pane']; pane = np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], np.float32); res = []
    for i in range(len(Qs)):
        Hp = cv2.getPerspectiveTransform(plane, Qs[i].astype(np.float32)); pc = cv2.perspectiveTransform(pane.reshape(-1, 1, 2), Hp).reshape(4, 2)
        Hd = cv2.getPerspectiveTransform(np.array([[0, 0], [640, 0], [640, 400], [0, 400]], np.float32), pc.astype(np.float32)); Hd = Hd/Hd[2, 2]
        res.append(dict(t=(s['f0']+i)/FPS, H=Hd.ravel().tolist(), pc=pc.tolist(), q=Qs[i].tolist()))
    return res
ONLY = sys.argv[3:]   # optional: shot keys to (re-)track; the others keep their rows in the existing track.json / drift.json
out = json.load(open(PROJ / 'track.json')) if ONLY and (PROJ / 'track.json').exists() else {}; drift = json.load(open(PROJ / 'drift.json')) if ONLY and (PROJ / 'drift.json').exists() else {}
def glass(Qs, s):
    """s['gq'] = the real glass corners at f0 (image px, TL TR BR BL) when the tracked quad q is only a patch of it: carry the glass with the same per-frame homography, so the pane can fill the glass"""
    if 'gq' not in s: return Qs
    g0 = np.array(s['gq'], np.float32).reshape(-1, 1, 2); q0 = np.array(Qs[0], np.float32)
    return np.array([cv2.perspectiveTransform(g0, cv2.getPerspectiveTransform(q0, np.array(q, np.float32))).reshape(4, 2) for q in Qs])
for k, s in CFG['shots'].items():
    if ONLY and k not in ONLY: continue
    g = frames(s['take'], s['f0'], s['f1']); n = len(g)
    if s['mode'] == 'object':
        Qo = smooth(object_track(g, s['q'], s.get('dil', 0), s.get('aff', 0))); out[k] = decorate(glass(Qo, s), s); drift[k] = {'mode': 'object', 'note': 'tracks the moving object itself; no static anchor'}
        if 'pt' in s:   # object-mode check (2026-12-10, s18): points ON the object (studs), template-matched per frame, vs the same points carried by the tracked quad; 'pt'/'pt2' small half-window because the object rotates a little
            res = []; hw = s.get('half', 14); lost = 0
            for key in ('pt', 'pt2'):
                if key not in s: continue
                tr = match_path(g, tuple(s[key]), half=hw, search=30); e = np.linalg.norm(carry(tuple(s[key]), Qo) - tr, axis=1)
                jump = np.r_[0, np.linalg.norm(np.diff(tr, axis=0), axis=1)] > 8; bad = np.convolve(jump, np.ones(3), 'same') > 0; bad |= np.maximum.accumulate(np.r_[False, np.abs(e[1:] - e[:-1]) > 12])   # template lost (jump, then it stays wrong): not the tracker's error
                lost += int(bad.sum()); res.append(e[~bad] if (~bad).sum() > 10 else e)
            drift[k].update(object_mean_px=round(float(np.mean([r.mean() for r in res])), 2), object_max_px=round(float(max(r.max() for r in res)), 1), frames=n, template_lost_frames=lost)
        print(k, drift[k]); continue
    Qn, ninl = static_track(g, s); Qn = smooth(Qn); Qo = smooth(object_track(g, s['q'], s.get('dil', 0), s.get('aff', 1)))
    rows = {}
    for tag, key in (('A', 'pt'), ('B', 'pt2')):
        truth = match_path(g, tuple(s[key])); rows[tag] = (np.linalg.norm(carry(tuple(s[key]), Qn)-truth, axis=1), np.linalg.norm(carry(tuple(s[key]), Qo)-truth, axis=1))
    mn = float(np.mean([r[0].mean() for r in rows.values()])); mo = float(np.mean([r[1].mean() for r in rows.values()]))
    use_new = mn <= mo; out[k] = decorate(glass(Qn if use_new else Qo, s), s)
    drift[k] = {'mode': 'static', 'used': 'static-anchor' if use_new else 'object-baseline', 'static_mean_px': round(mn, 2), 'baseline_mean_px': round(mo, 2),
                'static_max_px': round(float(max(r[0].max() for r in rows.values())), 1), 'baseline_max_px': round(float(max(r[1].max() for r in rows.values())), 1),
                'inliers_min': min(ninl), 'frames': n}
    print(k, drift[k])
json.dump(out, open(PROJ / 'track.json', 'w')); json.dump(drift, open(PROJ / 'drift.json', 'w'), indent=1)
