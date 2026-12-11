"""Frame-coverage rule: how much of the 9:16 frame each body fills, and the framing guarantees blockcheck lacks.
(Follow The Creator, shot 2: a back covered 78 % of the frame and passed every check; Theo: "Confusing".)
Occlusion is ignored on purpose: a body in front of the lens that is hidden behind a wall still tells you the camera is too close."""
import math
from .stage import BC, orbit_p
GX, GY = 54, 96                      # raster cells over the frame (9:16)
LIMIT_NEAR = 25.0                    # % of the frame the nearest body may fill (over-shoulder / two-shot / wide)
ERROR_NEAR = 40.0                    # above this the shot FAILS (Follow The Creator S2 was 78 %, Theo: \"Confusing\"); between LIMIT_NEAR and this: WARN
MIN_HEAD = 8.0                       # an 85 mm+ face close-up must show a head of at least this % of the frame
EDGE = 6.0                           # a wanted subject centre closer than this % to a frame edge is "at the edge"

def _mark(grid, cam, a, b, rad):
    """paint a capsule a-b (metres, radius rad) into the grid; returns False if fully behind the lens."""
    n = max(2, int(BC.norm(BC.sub(a, b)) / max(rad * .6, .02)) + 1); hit = False
    for i in range(n + 1):
        p = BC.lerp(a, b, i / n); sx, sy, zc = cam.proj(p)
        if sx is None: continue
        hit = True; rx = rad * 50 / (zc * cam.th); ry = rad * 50 / (zc * cam.tv)           # radii in % of frame width / height
        x0, x1 = max(0, int((sx - rx) / 100 * GX)), min(GX - 1, int((sx + rx) / 100 * GX))
        y0, y1 = max(0, int((sy - ry) / 100 * GY)), min(GY - 1, int((sy + ry) / 100 * GY))
        for gx in range(x0, x1 + 1):
            cx = (gx + .5) / GX * 100
            for gy in range(y0, y1 + 1):
                cy = (gy + .5) / GY * 100
                if ((cx - sx) / rx) ** 2 + ((cy - sy) / ry) ** 2 <= 1: grid[gy][gx] = 1
    return hit

def body_coverage(actor_json, cam, t):
    """-> dict(pct, head, torso, legs, arms, x0, x1, dist) of the frame one actor fills at time t, or None if it is not in front of the lens."""
    b = BC.actor_body(actor_json, t); res = {}; allg = [[0] * GX for _ in range(GY)]; seen = False
    parts = {"head": [(b["head"], b["head"], b["headR"] * 1.1)], "torso": [(b["hip"], b["neck"], b["torsoR"] * 1.15)],
             "legs": [(s[1], s[2], s[3]) for s in b["segs"] if s[5] == "leg"], "arms": [(s[1], s[2], s[3]) for s in b["segs"] if s[5] == "arm"]}
    for k, caps in parts.items():
        g = [[0] * GX for _ in range(GY)]
        for a, c, r in caps: seen |= _mark(g, cam, a, c, r)
        res[k] = 100.0 * sum(map(sum, g)) / (GX * GY)
        for y in range(GY):
            for x in range(GX): allg[y][x] |= g[y][x]
    if not seen: return None
    cols = [x for x in range(GX) if any(allg[y][x] for y in range(GY))]
    res["pct"] = 100.0 * sum(map(sum, allg)) / (GX * GY); res["x0"] = 100.0 * min(cols) / GX if cols else 0; res["x1"] = 100.0 * (max(cols) + 1) / GX if cols else 0
    res["dist"] = BC.norm(BC.sub(b["head"], cam.p)); return res

def shot_cams(shot, lens=None):
    """(cam at start, cam at end) of an animatic.json shot dict, honouring orbit moves."""
    L = shot["lens"]; c0 = BC.Cam(shot["p0"], shot["t0"], L); c1 = BC.Cam(shot["p1"], shot["t1"], L)
    o = shot.get("orbit")
    if o: c0 = BC.Cam(orbit_p(o["c"], o["r"], o["a0"], shot["p0"][2]), shot["t0"], L); c1 = BC.Cam(orbit_p(o["c"], o["r"], o["a1"], shot["p1"][2]), shot["t1"], L)
    return c0, c1

def shot_report(cfg, n, a, b, see=""):
    """coverage of every actor at start / middle / end of shot n (times a..b); returns (rows, problems)."""
    sh = cfg["shots"][n]; c0, c1 = shot_cams(sh); L = sh["lens"]; rows = []; probs = []
    wants = see.split() if see else []
    for lab, u in (("start", .05), ("mid", .5), ("end", .95)):
        t = a + (b - a) * u; cm = BC.Cam(*(_lerp_cam(sh, c0, c1, u)), L)
        for name, act in cfg["actors"].items():
            r = body_coverage(act, cm, t)
            if r and r["pct"] >= 1.0: rows.append((lab, name, r))
    near = {}
    for lab, name, r in rows:
        if r["pct"] > near.get(name, (0,))[0]: near[name] = (r["pct"], r, lab)
    for name, (pct, r, lab) in near.items():
        mine = [w for w in wants if w.split("^")[0].split("@")[0].startswith(name + ".")]
        hands_only = bool(mine) and all(".hand" in w for w in mine)
        face = [w for w in mine if w.startswith(name + ".face") or w.startswith(name + ".head")]
        if hands_only: continue                                   # a macro insert: the hand is the subject
        if face and L >= 85:                                      # face close-up: the head must be a real part of what fills the frame
            if r["head"] < MIN_HEAD: probs.append(f"ERROR S{n} {name} close-up at {L:g} mm shows a head of only {r['head']:.0f}% of the frame ({lab})")
            continue
        where = f"x {r['x0']:.0f}-{r['x1']:.0f}%, {r['dist']:.1f} m from the lens"
        if pct > ERROR_NEAR and mine: probs.append(f"ERROR S{n} {name} fills {pct:.0f}% of the frame at {lab} ({where}): move the camera back (cams.ots dist >= 2 m) or use cams.two_shot")
        elif pct > LIMIT_NEAR: probs.append(f"WARN S{n} {name} fills {pct:.0f}% of the frame at {lab} ({where}; limit {LIMIT_NEAR:.0f}%)" + ("" if mine else " [not a wanted subject: occlusion is not modelled, check the frame]"))
    for w in wants:                                               # subject at the edge
        key = w.split("^")[0].split("@")[0]
        if "@" in w or not (key.endswith(".head") or key.endswith(".face")): continue
        for lab, u in (("start", .05), ("end", .95)):
            if "^" in w and w.split("^")[1][:1] != ("0" if lab == "start" else "1"): continue
            tt = a + (b - a) * u; cmx = BC.Cam(*(_lerp_cam(sh, c0, c1, u)), L); name = key.split(".")[0]
            if name not in cfg["actors"]: continue
            hx, hy, zc = cmx.proj(BC.actor_body(cfg["actors"][name], tt)["head"])
            if hx is not None and 0 <= hx <= 100 and (hx < EDGE or hx > 100 - EDGE or hy < EDGE or hy > 100 - EDGE):
                probs.append(f"WARN S{n} {key} sits at the edge of the frame at {lab} (x {hx:.0f}%, y {hy:.0f}%)")
    return rows, probs

def _lerp_cam(sh, c0, c1, u):
    """position and aim at fraction u (smoothstep, like the animatic)."""
    e = BC.ease(u); aim = BC.lerp(sh["t0"], sh["t1"], e); o = sh.get("orbit")
    if o: return orbit_p(o["c"], o["r"], o["a0"] + (o["a1"] - o["a0"]) * e, BC.lerp(sh["p0"], sh["p1"], e)[2]), aim
    return BC.lerp(c0.p, c1.p, e), aim

def check(cfg, bsh, see=None, only=None):
    """every shot with a camera: list of problems (empty = pass) and the per-shot worst fill %."""
    probs = []; worst = {}
    for n, sh in sorted(cfg["shots"].items(), key=lambda kv: int(kv[0])):
        if only and n != only: continue
        if not sh or "p0" not in sh or n not in bsh: continue
        rows, p = shot_report(cfg, n, bsh[n]["a"] + .05, bsh[n]["b"] - .05, (see or {}).get(n, "")); probs += p
        worst[n] = max([r["pct"] for _, _, r in rows] or [0])
    return probs, worst
