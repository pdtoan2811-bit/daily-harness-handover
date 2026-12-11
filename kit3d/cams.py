"""Camera presets with framing guarantees. Each takes the Stage, a shot id and WORLD numbers (a target, a distance), writes one cam(...) row,
and returns the row's data. A fix is a parameter (dist, h, side), not a re-derivation. Presets that place a camera next to a body
(ots, two_shot, close) auto-back-off until that body fills <= cover.LIMIT_NEAR of the frame (head only for a close-up), and record what they did
in st.presets[n] so `kit3d build` can print it."""
import math
from .stage import BC, D2R, orbit_p, off, tilt_from, r3
from . import cover

def _u(v): n = BC.norm(v) or 1e-9; return [x / n for x in v]
def _flat(a, b): return _u([b[0] - a[0], b[1] - a[1], 0])
def _actor_cfg(st, name): return st.actors[name].json()

def _fit(st, name, cam_fn, t, lens, limit, steps=14, grow=0.25):
    """call cam_fn(extra) -> (p, aim) with extra metres of back-off until `name` fills <= limit % at time t. returns (p, aim, extra, pct)."""
    extra = 0.0; act = _actor_cfg(st, name); pct = 0
    for _ in range(steps):
        p, aim = cam_fn(extra); r = cover.body_coverage(act, BC.Cam(p, aim, lens), t); pct = r["pct"] if r else 0
        if pct <= limit: break
        extra += grow
    return p, aim, extra, round(pct, 1)

def ots(st, n, cid, words, near, far, t, dist=2.3, h=1.0, side="L", lens=35, shift=0.35, aim_h=1.25, track=None, limit=cover.LIMIT_NEAR):
    """over-the-shoulder: camera `dist` m BEHIND `near`, `shift` m to its `side` (L/R), looking through to `far`. Auto-backs off until `near` fills <= limit %.
    track=(dx, dy): the camera and aim both slide by that vector over the shot (dolly with the action)."""
    hn, hf = st.actors[near].head(t), st.actors[far].head(t); d = _flat(hf, hn)          # from far to near, then continue behind near
    lf = [-d[1], d[0], 0] if side == "L" else [d[1], -d[0], 0]
    def fn(extra): return ([hn[0] + d[0] * (dist + extra) + lf[0] * shift, hn[1] + d[1] * (dist + extra) + lf[1] * shift, h], [hf[0], hf[1], aim_h])
    p, aim, extra, pct = _fit(st, near, fn, t, lens, limit)
    while st.room_boxes and not st.room_at(p) and dist + extra > 1.2: dist -= 0.1; p, aim = fn(extra)
    note = {} if st.room_at(p) or not st.room_boxes else dict(outside_room=True)
    p1, a1 = (off(p, [track[0], track[1], 0]), off(aim, [track[0], track[1], 0])) if track else (None, None)
    st.cam(n, cid, words, lens, r3(p), r3(aim), p1, a1); st.presets[str(n)] = dict(preset="ots", dist=round(dist + extra, 2), near_pct=pct, backed_off=round(extra, 2), **note); return p, aim

def two_shot(st, n, cid, words, a, b, t, h=1.3, lens=35, side="S", margin=0.12, aim_h=1.25, push=None, min_lens=24):
    """both people in frame, camera perpendicular to the line a-b on `side` ("S","N","E","W" compass side or "L"/"R" of a->b), distance solved from the lens
    so the pair spans (1 - 2*margin) of the frame WIDTH. Room-aware: if that distance leaves the room it widens the lens (down to min_lens), then tries the
    opposite side; the preset records what it did. push=m: dolly in by that much over the shot."""
    pa, pb = st.actors[a].head(t), st.actors[b].head(t); mid = [(pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2]; span = math.hypot(pb[0] - pa[0], pb[1] - pa[1]) + 0.7
    ab = _flat(pa, pb); N = {"L": [-ab[1], ab[0]], "R": [ab[1], -ab[0]], "S": [0, -1], "N": [0, 1], "E": [1, 0], "W": [-1, 0]}
    first = N[side]; tries = [(first, lens), ([-first[0], -first[1]], lens)]; got = None
    for nrm, ln in tries:
        for L in [ln] + [x for x in (28, 24) if min_lens <= x < ln]:
            th = 18 / L * 9 / 16; dist = span / (2 * th * (1 - 2 * margin)); p = [mid[0] + nrm[0] * dist, mid[1] + nrm[1] * dist, h]
            if st.room_at(p) or not st.room_boxes: got = (nrm, L, dist, p); break
        if got: break
    fits = bool(got)
    if not got: th = 18 / lens * 9 / 16; dist = span / (2 * th * (1 - 2 * margin)); got = (first, lens, dist, [mid[0] + first[0] * dist, mid[1] + first[1] * dist, h])
    nrm, L, dist, p = got; aim = [mid[0], mid[1], aim_h]
    p1 = [mid[0] + nrm[0] * (dist - push), mid[1] + nrm[1] * (dist - push), h] if push else None
    st.cam(n, cid, words, L, r3(p), r3(aim), r3(p1) if p1 else None, r3(aim) if p1 else None)
    st.presets[str(n)] = dict(preset="two_shot", dist=round(dist, 2), lens=L, span=round(span, 2), fits_room=fits, flipped=nrm != first); return p, aim

def close_85(st, n, cid, words, who, t, az=168, az2=None, dist=1.4, h=None, lens=85, aim_dz=-0.03):
    """face close-up: orbit of `az2 - az` deg at radius `dist` around `who`'s head, camera at head height (or h). Faceless: it is the head silhouette."""
    hd = st.actors[who].head(t); c = [hd[0], hd[1]]; z = h if h is not None else hd[2]; az2 = az if az2 is None else az2
    kw = dict(orbit=dict(c=c, r=dist, a0=az, a1=az2)) if az2 != az else {}
    st.cam(n, cid, words, lens, orbit_p(c, dist, az, z), off(hd, [0, 0, aim_dz]), orbit_p(c, dist, az2, z), off(hd, [0, 0, aim_dz]), **kw)
    st.presets[str(n)] = dict(preset="close_85", dist=dist); return hd

def orbit(st, n, cid, words, center, r, a0, a1, z, aim, lens=50, aim1=None):
    """orbit around `center` (x, y) from bearing a0 to a1 (deg; 0 = EAST, 90 = NORTH) at radius r and height z, looking at `aim`."""
    st.cam(n, cid, words, lens, orbit_p(center, r, a0, z), list(aim), orbit_p(center, r, a1, z), list(aim1 or aim), orbit=dict(c=list(center), r=r, a0=a0, a1=a1))
    st.presets[str(n)] = dict(preset="orbit", r=r, deg=a1 - a0)

def insert_push(st, n, cid, words, target, frm, d0=0.6, d1=0.3, lens=50, z=None, aim_dz=0.0):
    """macro insert: look at `target` from direction `frm` (compass bearing deg the camera sits at, 0 = EAST/90 = NORTH, or 'down'); push from d0 to d1 m."""
    if frm == "down":
        p0 = [target[0], target[1] - 0.02, target[2] + d0]; p1 = [target[0], target[1] - 0.02, target[2] + d1]
    else:
        zz = target[2] + 0.05 if z is None else z; p0 = orbit_p(target, d0, frm, zz); p1 = orbit_p(target, d1, frm, zz)
    aim = off(target, [0, 0, aim_dz]); st.cam(n, cid, words, lens, r3(p0), aim, r3(p1), aim); st.presets[str(n)] = dict(preset="insert_push", d0=d0, d1=d1)

def crane(st, n, cid, words, p, aim0, dz, aim1=None, lens=35):
    """crane: camera rises (dz > 0) or drops (dz < 0) by dz m over the shot; aim goes aim0 -> aim1."""
    st.cam(n, cid, words, lens, list(p), list(aim0), off(p, [0, 0, dz]), list(aim1 or aim0)); st.presets[str(n)] = dict(preset="crane", dz=dz)

def dolly_track(st, n, cid, words, p0, p1, aim0, aim1=None, lens=35, **kw):
    """straight track p0 -> p1 with the aim going aim0 -> aim1 (default: the same offset)."""
    st.cam(n, cid, words, lens, list(p0), list(aim0), list(p1), list(aim1 or aim0), **kw); st.presets[str(n)] = dict(preset="dolly_track", run=round(BC.norm(BC.sub(p1, p0)), 2))

def tilt(st, n, cid, words, p, end, deg, lens=50):
    """locked camera at p that tilts `deg` onto `end` (deg > 0 tilts down onto it, < 0 up onto it)."""
    st.cam(n, cid, words, lens, list(p), tilt_from(p, end, deg), None, list(end)); st.presets[str(n)] = dict(preset="tilt", deg=deg)
