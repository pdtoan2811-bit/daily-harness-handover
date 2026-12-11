#!/usr/bin/env python3
"""blockcheck.py - FREE numeric check of a 3D blockout + animatic (no Blender, no credits). Run before any render or take.

Why (The Interrogation v2, 2026-12-07, the owner: "so weird"): a script-generated blockout put arms pointing backward at the
lens, folded the seated people in half, kept a solid 0.9 m block as the table, aimed close cameras at a slab, and made every
second camera position "push in 0.3 m" whatever the coverage words said. Nobody had measured what each camera sees.

  python3 -I tools/blockcheck.py SLUG              pass/fail per rule, exit 1 on any FAIL (blockout.py check calls this)
  python3 -I tools/blockcheck.py SLUG --table      + the per-shot table (subjects: in frame, screen x/y %, distance m)
  python3 -I tools/blockcheck.py SLUG --shot 16    one shot in detail
  ... --all                                          list every issue (default: 12 per rule)
  ... --cov FILE --anim FILE                         audit another copy (before/after) with the same rules

Camera model = tools/animatic_hf.py: pinhole, 9:16 portrait, lens on the frame HEIGHT (36 mm across the 1920 px side):
vertical FOV = 2 atan(18/lens), horizontal = 2 atan(9/16 * 18/lens). Up = +Z. Actor model = animatic_hf.py (legacy and 'pose').
Sources: assets/coverage.md (camera lines '- ID - looking DIR ...', 'Screen rules:', '## BLOCKOUT'), brief.md (shots, lens mm),
assets/blockout/animatic.json (actors, props, shots p0/p1/t0/t1/lens). Optional rows in ## BLOCKOUT (blockout.py ignores them):
  ROOM name | x0 x1 | y0 y1 | z0 z1                         a room volume; every camera must sit inside one
  SEE  S<n> | subj subj@R subj^0 subj^1@L | -subj          must be in frame (start AND end; ^0 start only, ^1 end only;
                                                             @L @R @T @B screen half), -subj = must NOT be in frame
       subj = a set row name, a prop, or <actor>.head|torso|handL|handR. No SEE row: subjects are guessed from the words.
  AT   name | t0 t1 | x a b | y a b | z a b                 a prop / actor part sits inside the box for the whole window
  NEAR a b dist | t0 t1                                      two things stay within dist metres (a cuffed case)
  ARC  actor | shots 1-18 | z0 z1 | up|down|any              CAMERA ARC: shots whose first SEE subject is <actor>.head (WARN)
       OPT-IN face check (2026-12-08, Marketing Museum "no chemistry", backs of heads): a SEE token <actor>.face = <actor>.head in frame
       AND the face turned to the lens: the angle between where the head points (body yaw + the animatic's head turn: 'gaze' keys,
       or the faces auto-turn toward the speaker) and the head->camera line <= 75 deg (3/4 view or better), at start and end.
       Rule 'face' is only listed when a project uses the token.
Rules: shots (every generated brief shot has a camera, lens = brief mm, CAM row = p0/t0), room (inside a ROOM, not inside a box
or a person), frame (SEE subjects in frame + not hidden + on the named side), side (heading = 'looking DIR' words and Screen
rules; a top-down camera needs a heading), move (move length = the words +-25 %), height (+-0.12 m, 'N m from him' +-25 %),
body (seated people sit, limbs within human proportions, hands reachable, no limb blob filling the lens), props (AT, NEAR)."""
import os, re, sys, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
OVR = {}   # --cov FILE / --anim FILE: audit another copy (e.g. assets/blockout/_before/) with the same rules
D2R = math.pi / 180

# ---------- vector helpers
def add(a, b): return [a[i] + b[i] for i in range(3)]
def sub(a, b): return [a[i] - b[i] for i in range(3)]
def mul(a, k): return [x * k for x in a]
def dot(a, b): return sum(a[i] * b[i] for i in range(3))
def cross(a, b): return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
def norm(a): return math.sqrt(dot(a, a))
def unit(a): n = norm(a) or 1e-9; return [x / n for x in a]
def ease(u): return u * u * (3 - 2 * u)
def lerp(a, b, u): return [a[i] + (b[i] - a[i]) * u for i in range(len(a))]
def rx(v, a): c, s = math.cos(a), math.sin(a); return [v[0], v[1] * c - v[2] * s, v[1] * s + v[2] * c]
def ry(v, a): c, s = math.cos(a), math.sin(a); return [v[0] * c + v[2] * s, v[1], -v[0] * s + v[2] * c]
def rz(v, a): c, s = math.cos(a), math.sin(a); return [v[0] * c - v[1] * s, v[0] * s + v[1] * c, v[2]]
def rot_zyx(v, r):  # three.js Euler order 'ZYX' (= Blender XYZ): M = Rz * Ry * Rx
    return rz(ry(rx(v, r[0] * D2R), r[1] * D2R), r[2] * D2R)

def sample(keys, t):  # animatic_hf.py sample(): keys [t, v1..vn], smoothstep between keys
    if t <= keys[0][0]: return list(keys[0][1:])
    for i in range(len(keys) - 1):
        a, b = keys[i], keys[i + 1]
        if t <= b[0]:
            u = ease((t - a[0]) / max(1e-6, b[0] - a[0])); return [a[j] + (b[j] - a[j]) * u for j in range(1, len(a))]
    return list(keys[-1][1:])

# ---------- actor model (identical maths in tools/animatic_hf.py)
def actor_body(a, t):
    x, y, z, yaw, bend = (sample(a["keys"], t) + [0, 0, 0, 0, 0])[:5]
    H = a["height"]; Y = yaw * D2R; fwd = [math.cos(Y), math.sin(Y), 0]; left = [-math.sin(Y), math.cos(Y), 0]; up = [0, 0, 1]
    smiley = a.get("look") == "smiley"
    if not a.get("pose"):                                   # legacy stand-in (The Bridge): straight legs, hinge at the hip
        h = H / 1.75; hip = [x, y, z + .92 * h]; B = bend * D2R
        loc = lambda v: add(hip, rz(ry(v, B), Y))
        head = loc([0, 0, .79 * h]); torso = loc([0, 0, .3 * h]); hr = .16 if smiley else .11
        out = dict(legacy=True, hip=hip, head=head, headR=hr, torso=torso, torsoR=.17, neck=loc([0, 0, .62 * h]), segs=[], H=H, fwd=fwd, yaw=yaw, bend=bend, z=z)
        for side, s in (("L", 1), ("R", -1)):
            p, b, c = (sample(a.get("parts", {}).get("arm" + side, [[0, 0, 0, 0]]), t) + [0, 0, 0])[:3]
            sh = [0, .21 * h * s, .58 * h]; hand = add(sh, ry(rx([0, 0, -.6 * h], -c * D2R * s), p * D2R))
            out["sh" + side] = loc(sh); out["hand" + side] = loc(hand)
            out["segs"].append(("arm" + side, out["sh" + side], out["hand" + side], .05, .6 * h, "arm"))
        return out
    seated = a["pose"] == "seated"; seat = a.get("seat", .46)
    hip = [x, y, z + (seat + .06 if seated else .53 * H)]
    spine = add(mul(up, math.cos(bend * D2R)), mul(fwd, math.sin(bend * D2R)))
    Lt = .30 * H; neck = add(hip, mul(spine, Lt)); hr = .16 if smiley else .065 * H
    head = add(hip, mul(spine, Lt + .04 * H + hr)); w = .115 * H
    out = dict(legacy=False, hip=hip, head=head, headR=hr, left=left, torso=add(hip, mul(spine, Lt / 2)), torsoR=a.get("girth", .15 if a.get("look") == "woman" else .17),
               neck=neck, segs=[], H=H, fwd=fwd, yaw=yaw, bend=bend, z=z)
    Lu, Lf = .186 * H, .146 * H + .04
    hands = a.get("hands", {})
    for side, s in (("L", 1), ("R", -1)):
        sh = add(add(neck, mul(left, w * s)), mul(spine, -.02)); out["sh" + side] = sh
        if hands.get(side): T = sample(hands[side], t)[:3]
        elif seated: T = add(add(hip, mul(fwd, .22 * H)), add(mul(left, .1 * H * s), [0, 0, .1]))
        else: T = add(add(sh, [0, 0, -(Lu + Lf) * .96]), mul(left, .03 * s))
        d = sub(T, sh); dl = norm(d); reach = Lu + Lf
        out["reach" + side] = dl / reach
        if dl > reach - 1e-3: T = add(sh, mul(unit(d), reach - 1e-3)); d = sub(T, sh); dl = norm(d)
        u = unit(d); pole = add(add([0, 0, -1], mul(left, .5 * s)), mul(fwd, -.3)); pole = unit(sub(pole, mul(u, dot(pole, u))))
        aa = (Lu * Lu - Lf * Lf + dl * dl) / (2 * dl); hh = math.sqrt(max(0, Lu * Lu - aa * aa))
        el = add(add(sh, mul(u, aa)), mul(pole, hh)); out["el" + side] = el; out["hand" + side] = T
        out["segs"] += [("upper" + side, sh, el, .05 if smiley or a.get("look") == "man" else .045, Lu, "arm"),
                        ("fore" + side, el, T, .04, Lf, "arm")]
        hj = add(hip, mul(left, .055 * H * s))
        if seated: kn = add(add(hj, mul(fwd, .245 * H)), [0, 0, .02]); ft = [kn[0] + fwd[0] * .03, kn[1] + fwd[1] * .03, z + .04]
        else: kn = add(hj, [0, 0, -hip[2] / 2 + z / 2]); ft = [hj[0], hj[1], z + .04]
        if a.get("stride") and not seated:   # opt-in: animatic_hf.py stride (feet swing along the walk)
            p0, p1 = sample(a["keys"], t - .05), sample(a["keys"], t + .05); sp = math.hypot(p1[0] - p0[0], p1[1] - p0[1]) / .1
            m = min(1, sp / .6); ph = math.sin(t * 2 * math.pi * .95) * s; sw = .26 * H / 1.75 * m * ph
            ft = [hj[0] + fwd[0] * sw, hj[1] + fwd[1] * sw, z + .04 + .05 * m * max(0, -ph)]
            kn = [(hj[0] + ft[0]) / 2 + fwd[0] * .05 * m, (hj[1] + ft[1]) / 2 + fwd[1] * .05 * m, (hj[2] + ft[2]) / 2]
        out["segs"] += [("thigh" + side, hj, kn, .07, .245 * H, "leg"), ("shin" + side, kn, ft, .05, .3 * H, "leg")]
    return out

def part_pos(cfg, name, t):
    """world point(s) + radius for a subject name at time t; None if unknown."""
    if "." in name:
        act, part = name.split(".", 1)
        if act not in cfg["actors"]: return None
        b = actor_body(cfg["actors"][act], t)
        if part == "head": return dict(c=b["head"], r=b["headR"], kind="ball", own=act)
        if part == "torso": return dict(c=b["torso"], r=b["torsoR"], kind="ball", own=act)
        if part in ("handL", "handR"): return dict(c=b["hand" + part[-1]], r=.05, kind="ball", own=act)
        return None
    if name in cfg.get("props", {}):
        p = cfg["props"][name]; c, r = prop_at(cfg, name, t)
        return dict(c=c, size=p["size"], rot=r, kind="box", own=name)
    for h in cfg.get("holo3d", []):   # opt-in: a holo3d id as a SEE subject (its centre, radius = half its size), e.g. a hologram pane that must be in frame
        if h.get("id") == name:
            c = h.get("at") or sample(h["keys"], t)
            return dict(c=list(c), r=(max(h["size"]) / 2 * .6 if h.get("size") else h.get("r", .1) * .6), kind="ball", own=name)
    return None

def prop_at(cfg, name, t):  # animatic_hf.py placeProp()
    p = cfg["props"][name]
    if "keys" not in p:   # e.g. The Bridge tablet: held at the chest of p["follow"] (animatic_hf handPos 'chest')
        a = cfg["actors"][p["follow"]]; x, y, z, yaw = (sample(a["keys"], t) + [0, 0, 0, 0])[:4]; h = a["height"] / 1.75
        return add([x, y, z], [*rz([.32, .12, 0], yaw * D2R)[:2], 1.22 * h]), [0, -25, yaw + 90]
    ks = p["keys"]; i = 0
    while i < len(ks) - 2 and t > ks[i + 1][0]: i += 1
    t0, v0 = ks[i]; t1, v1 = ks[min(i + 1, len(ks) - 1)]
    def val(v):
        if v == "ear":   # opt-in: at the LEFT ear of p["follow"] (animatic_hf.py)
            b = actor_body(cfg["actors"][p["follow"]], t); return add(add(b["head"], mul(b["left"], b["headR"] * .95)), [0, 0, -b["headR"] * .1]) + [0, 0, b["yaw"]]
        if v == "hand":
            b = actor_body(cfg["actors"][p["follow"]], t); h = b.get("hand" + p.get("hand", "R")[-1], b["hip"])
            return list(h) + [0, 0, b["yaw"]]
        return list(v)
    u = 0 if t <= t0 else 1 if t >= t1 else ease((t - t0) / max(1e-6, t1 - t0))
    q = lerp(val(v0), val(v1), u)
    return q[:3], q[3:6]

def head_yaw(cfg, name, t, speaker):
    """compass-free math yaw (deg, 0 = EAST) the head of <name> points at time t: animatic_hf.py faces/gaze logic."""
    a = cfg["actors"][name]; b = actor_body(a, t); yaw = b["yaw"]; lim = cfg.get("faces_turn", 50) or 50
    wrap = lambda d: (d + 540) % 360 - 180
    hy = (sample(a["parts"]["head"], t)[0] if a.get("parts", {}).get("head") else 0)
    if not cfg.get("faces"): return yaw + hy
    tgt = None
    if a.get("gaze"):
        k = a["gaze"][0][1]
        for g in a["gaze"]:
            if t >= g[0]: k = g[1]
        if isinstance(k, list): tgt = k
        elif k in cfg["actors"]: tgt = actor_body(cfg["actors"][k], t)["head"]
        elif k in cfg.get("props", {}): tgt = prop_at(cfg, k, t)[0]
        else: tgt = next((h.get("at") or sample(h["keys"], t) for h in cfg.get("holo3d", []) if h.get("id") == k), None)
        if tgt: return yaw + hy + max(-lim, min(lim, wrap(math.degrees(math.atan2(tgt[1] - b["head"][1], tgt[0] - b["head"][0])) - yaw)))
        return yaw + hy
    if a.get("look") == "smiley": return yaw + hy
    others = [k for k, v in cfg["actors"].items() if k != name and v.get("pose") and v.get("look") != "smiley"]
    tn = others[0] if speaker == name and others else (speaker if speaker in others else ("smiley" if "smiley" in cfg["actors"] else (others[0] if others else None)))
    if tn:
        tb = actor_body(cfg["actors"][tn], t)["head"]
        hy += max(-lim, min(lim, wrap(math.degrees(math.atan2(tb[1] - b["head"][1], tb[0] - b["head"][0])) - yaw))) * .85
    return yaw + hy

def face_angle(cfg, name, t, cam_p, speaker):
    """degrees between where the head points and the head->camera line (0 = looking into the lens)."""
    b = actor_body(cfg["actors"][name], t); hy = head_yaw(cfg, name, t, speaker) * D2R
    d = sub(cam_p, b["head"]); bc = math.atan2(d[1], d[0])
    return abs(math.degrees((bc - hy + math.pi) % (2 * math.pi) - math.pi))

# ---------- sources
def load(slug):
    P = os.path.join(HERE, "..", "projects", slug)
    cov = open(OVR.get("cov") or os.path.join(P, "assets", "coverage.md"), encoding="utf-8").read()
    cfgp = OVR.get("anim") or os.path.join(P, "assets", "blockout", "animatic.json")
    cfg = json.load(open(cfgp)) if os.path.exists(cfgp) else {"actors": {}, "props": {}, "shots": {}}
    brief = open(os.path.join(P, cfg.get("brief", "brief.md")), encoding="utf-8").read()   # opt-in animatic.json "brief" (a proposed shot list)
    m = re.search(r"^## BLOCKOUT[^\n]*\n(.*?)(?=^## |\Z)", cov, re.S | re.M)
    rows = [l.strip() for l in (m.group(1).splitlines() if m else [])]
    f = lambda s: [float(x) for x in s.split()]
    S = dict(boxes=[], cams={}, rooms=[], see={}, at=[], near=[], arc=[], frame=None)
    for r in rows:
        mm = re.match(r"(BOX|CYL|BALL|CAM|ROOM|SEE|AT|NEAR|ARC|FRAME)\b\s*(.*)", r)
        if not mm: continue
        kind, rest = mm.groups(); parts = [p.strip() for p in rest.split("|")]
        try:
            if kind in ("BOX", "CYL", "BALL"):
                o = dict(kind=kind, name=parts[0], loc=f(parts[1]), dim=f(parts[2]), mat=parts[3], rot=[0, 0, 0], rep=(1, [0, 0, 0]))
                for extra in parts[4:]:
                    k, v = extra.split(None, 1)
                    if k == "rot": o["rot"] = f(v)
                    if k == "repeat": n, *d = f(v); o["rep"] = (int(n), d)
                for i in range(o["rep"][0]):
                    S["boxes"].append(dict(o, name=o["name"] + (f"_{i}" if o["rep"][0] > 1 else ""), base=o["name"], loc=add(o["loc"], mul(o["rep"][1], i))))
            elif kind == "CAM": S["cams"][parts[0]] = dict(p=f(parts[1]), t=f(parts[2]), lens=float(parts[3]))
            elif kind == "ROOM": S["rooms"].append(dict(name=parts[0], x=f(parts[1]), y=f(parts[2]), z=f(parts[3])))
            elif kind == "SEE": S["see"][parts[0].lstrip("S")] = dict(want=parts[1].split(), avoid=[w.lstrip("-") for w in (parts[2].split() if len(parts) > 2 else [])])
            elif kind == "AT":
                rng = {p.split()[0]: f(" ".join(p.split()[1:])) for p in parts[2:] if p and p.split()[0] in "xyz"}
                S["at"].append(dict(name=parts[0], t=f(parts[1]), rng=rng))
            elif kind == "NEAR": a, b, dd = parts[0].split(); S["near"].append(dict(a=a, b=b, d=float(dd), t=f(parts[1])))
            elif kind == "ARC":
                sh = re.findall(r"\d+", parts[1]); S["arc"].append(dict(actor=parts[0], s0=int(sh[0]), s1=int(sh[1]), z=f(parts[2]), dir=parts[3]))
            elif kind == "FRAME": S["frame"] = parts[0]
        except Exception as e:
            S.setdefault("bad", []).append(f"{r[:60]} ({e})")
    cams = {}
    for mm in re.finditer(r"^- ((?:[A-Z]+-)?C\d+) - (.*)$", cov, re.M):
        words = mm.group(2); shots = []
        for g in re.findall(r"\b[Ss]hots? ((?:\d+(?:\s*,\s*|\s+and\s+|\s*))+)", words): shots += re.findall(r"\d+", g)
        cams[mm.group(1)] = dict(words=words, shots=shots)
    rules = {}
    sr = re.search(r"^Screen rules:\s*\n((?:- .*\n?)+)", cov, re.M)
    if sr:
        for l in sr.group(1).splitlines():
            mm = re.match(r"- (Looking (\w+)|Top-down) \(([^)]*)\)", l)
            if mm:
                for cid in re.findall(r"[A-Z]+-C\d+", mm.group(3)): rules[cid] = (mm.group(2) or "DOWN").upper()
    bshots = {}
    for mm in re.finditer(r"^\|\s*(\d+)\s*\|\s*([\d.]+)-([\d.]+)\s*\|\s*(\w+)\s*\|([^|]*)\|([^|]*)\|([^|]*)\|([^|]*)\|", brief, re.M):
        n = mm.group(1)
        if n in bshots: continue
        cam = mm.group(7); lens = re.search(r"(\d+)\s*mm", cam)
        gen = not re.search(r"(?i)real screen|end card|real read|^\s*$", cam) and mm.group(4) != "I"
        who = re.match(r"\s*(?:TAKE|VO)\s+(\w+)", mm.group(6))
        bshots[n] = dict(a=float(mm.group(2)), b=float(mm.group(3)), grp=mm.group(4), cam=cam.strip(), lens=int(lens.group(1)) if lens else None, gen=gen, pic=mm.group(5).strip(), move=mm.group(8).strip(),
                         who=who.group(1) if who else "")
    return P, cov, cfg, S, cams, rules, bshots

# ---------- camera
class Cam:
    def __init__(s, p, t, lens):
        s.p = p; f = sub(t, p)
        if norm(cross(f, [0, 0, 1])) < 1e-9: f = [f[0] - 1e-4, f[1], f[2]]   # three.js lookAt nudge for a dead-vertical aim
        s.f = unit(f); s.r = unit(cross(s.f, [0, 0, 1])); s.u = cross(s.r, s.f)
        s.tv = 18 / lens; s.th = s.tv * 9 / 16
    def proj(s, X):
        v = sub(X, s.p); zc = dot(v, s.f)
        if zc < .03: return None, None, zc
        return 50 + 50 * dot(v, s.r) / zc / s.th, 50 - 50 * dot(v, s.u) / zc / s.tv, zc
    def heading(s): return math.degrees(math.atan2(s.f[0], s.f[1])) % 360   # compass: 0 = NORTH, 90 = EAST
    def pitch(s): return math.degrees(math.asin(max(-1, min(1, s.f[2]))))

def box_aabb(b):
    if b["kind"] == "BOX": hx, hy, hz = [d / 2 for d in b["dim"]]
    elif b["kind"] == "CYL": hx = hy = b["dim"][0]; hz = b["dim"][1] / 2
    else: hx = hy = hz = b["dim"][0]
    if any(abs(a) > 1e-6 for a in b["rot"]):
        pts = [rot_zyx([sx * hx, sy * hy, sz * hz], b["rot"]) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
        hx, hy, hz = [max(abs(p[i]) for p in pts) for i in range(3)]
    c = b["loc"]; return [c[0] - hx, c[1] - hy, c[2] - hz], [c[0] + hx, c[1] + hy, c[2] + hz]

def inside(pt, lo, hi, pad=0.0): return all(lo[i] - pad <= pt[i] <= hi[i] + pad for i in range(3))
def ray_box(o, d, lo, hi, tmax):
    t0, t1 = 0.0, tmax
    for i in range(3):
        if abs(d[i]) < 1e-12:
            if o[i] < lo[i] or o[i] > hi[i]: return False
            continue
        a, b = (lo[i] - o[i]) / d[i], (hi[i] - o[i]) / d[i]
        if a > b: a, b = b, a
        t0, t1 = max(t0, a), min(t1, b)
        if t0 > t1: return False
    return True
def ray_ball(o, d, c, r, tmax):
    oc = sub(o, c); b = dot(oc, d); cc = dot(oc, oc) - r * r; disc = b * b - cc
    if disc < 0: return False
    tt = -b - math.sqrt(disc); return 1e-3 < tt < tmax

def occluders(cfg, S, t):
    hide = set(cfg.get("set_override", []))
    occ = [("box", b["name"], *box_aabb(b), b.get("base")) for b in S["boxes"] if b["mat"] != "glass" and b.get("base") not in hide and b["name"] not in hide]
    for n, p in cfg.get("props", {}).items():
        c, r = prop_at(cfg, n, t)
        if c[2] < -0.5 or p.get("glass"): continue
        pts = [add(c, rot_zyx([sx * p["size"][0] / 2, sy * p["size"][1] / 2, sz * p["size"][2] / 2], r)) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
        occ.append(("box", n, [min(q[i] for q in pts) for i in range(3)], [max(q[i] for q in pts) for i in range(3)], n))
    for n, a in cfg.get("actors", {}).items():
        b = actor_body(a, t)
        occ.append(("ball", n + ".head", b["head"], b["headR"], n))
        for k in (0.2, 0.5, 0.8): occ.append(("ball", n + ".torso", lerp(b["hip"], b["neck"], k), b["torsoR"] * .9, n))
    return occ

def subject_points(cfg, S, name, t):
    """sample points of a subject (list), or None if the name is unknown."""
    pp = part_pos(cfg, name, t)
    if pp and pp["kind"] == "ball":
        c, r = pp["c"], pp["r"]; return [c] + [add(c, v) for v in ([r * .7, 0, 0], [-r * .7, 0, 0], [0, r * .7, 0], [0, -r * .7, 0], [0, 0, r * .7], [0, 0, -r * .7])]
    if pp and pp["kind"] == "box":
        c, sz, r = pp["c"], pp["size"], pp["rot"]
        return [c] + [add(c, rot_zyx([i * sz[0] * .45, j * sz[1] * .45, k * sz[2] * .45], r)) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]
    bs = [b for b in S["boxes"] if b["name"] == name or b.get("base") == name]
    if bs:
        pts = []
        for b in bs:
            lo, hi = box_aabb(b); pts += [lerp(lo, hi, 0.5)] + [[lo[0] + (hi[0] - lo[0]) * i, lo[1] + (hi[1] - lo[1]) * j, lo[2] + (hi[2] - lo[2]) * k] for i in (.1, .5, .9) for j in (.1, .5, .9) for k in (.1, .5, .9)]
        return pts
    return None

def visible(cam, pt, occ, own):
    sx, sy, zc = cam.proj(pt)
    if sx is None or not (0 <= sx <= 100 and 0 <= sy <= 100): return False, sx, sy, zc, None
    d = sub(pt, cam.p); L = norm(d); u = unit(d)
    for o in occ:
        if own and (o[-1] == own or o[1] == own or (o[1].startswith(own + "_") and o[0] == "box")): continue
        if o[0] == "box":
            if inside(pt, o[2], o[3], .002): continue
            if ray_box(cam.p, u, o[2], o[3], L - .02): return False, sx, sy, zc, o[1]
        else:
            if norm(sub(pt, o[2])) <= o[3] + .002: continue
            if ray_ball(cam.p, u, o[2], o[3], L - .02): return False, sx, sy, zc, o[1]
    return True, sx, sy, zc, None

def look(cfg, S, cam, name, t):
    """-> dict(in_frame bool, x, y (centre %), dist, frac visible, blocked_by) or None (unknown subject)"""
    pts = subject_points(cfg, S, name, t)
    if pts is None: return None
    occ = occluders(cfg, S, t); own = name.split(".")[0] if "." in name else name
    res = [visible(cam, p, occ, own) for p in pts]
    sx, sy, zc = cam.proj(pts[0]); frac = sum(r[0] for r in res) / len(res)
    blk = [r[4] for r in res if r[4]]
    big = len(pts) > 9   # set rows / boxes: any visible part counts; small things need their centre
    ok = res[0][0] or (big and frac > 0) or (not big and frac >= .4)
    return dict(ok=ok, x=sx, y=sy, dist=norm(sub(pts[0], cam.p)), frac=frac, blk=(max(set(blk), key=blk.count) if blk else None))

# ---------- words
COMPASS = {"NORTH": 0, "NORTH-NORTH-EAST": 22.5, "NORTH-EAST": 45, "EAST-NORTH-EAST": 67.5, "EAST": 90, "EAST-SOUTH-EAST": 112.5, "SOUTH-EAST": 135,
           "SOUTH-SOUTH-EAST": 157.5, "SOUTH": 180, "SOUTH-SOUTH-WEST": 202.5, "SOUTH-WEST": 225, "WEST-SOUTH-WEST": 247.5, "WEST": 270,
           "WEST-NORTH-WEST": 292.5, "NORTH-WEST": 315, "NORTH-NORTH-WEST": 337.5}
def words_spec(w, table_top):
    s = {}
    m = re.search(r"looking ((?:NORTH|SOUTH|EAST|WEST)(?:-(?:NORTH|SOUTH|EAST|WEST)){0,2})", w)
    if m and m.group(1) in COMPASS: s["dir"] = COMPASS[m.group(1)]
    if re.search(r"(?i)top-down", w): s["dir"] = "DOWN"
    if re.search(r"looking \S+ and UP|looking UP", w): s["pitch"] = "up"
    if re.search(r"looking \S+ and DOWN|looking DOWN", w): s["pitch"] = "down"
    hs = []
    for pat, rel in ((r"\bstarts ([\d.]+) m high", 0), (r"([\d.]+) m (?:high|above)", None), (r"(?:table level|table height|profile at|\bat|\bfrom),? ([\d.]+) m\b(?! from| radius| along| past| out| away)", 0),
                     (r", ([\d.]+) m,", 0)):
        for mm in re.finditer(pat, w):
            above = "above" in w[mm.start():mm.end() + 1]
            hs.append((mm.start(), float(mm.group(1)) + (table_top if above and table_top is not None else 0)))
    m = re.search(r"(?:cranes? (?:down|up) to|craning (?:up|down) to|jibbing (?:up|down) to|end(?:s)? (?:LOW |HIGH )?at|rising to) ([\d.]+) m", w)
    if m: s["z1"] = float(m.group(1)); hs = [h for h in hs if not (m.start() <= h[0] <= m.end())]
    if hs: s["z0"] = sorted(hs)[0][1]
    m = re.search(r"([\d.]+) m from (?:him|her)", w)
    if m: s["from"] = float(m.group(1))
    mv = []
    for pat, kind in ((r"push(?:es)? (?:in |down )?([\d.]+) m", "trans"), (r"pull(?:s)? back ([\d.]+) m", "trans"), (r"track(?: of)? ([\d.]+) m", "trans"), (r"drift(?:s)?(?: of)? ([\d.]+) m", "trans"),
                      (r"dolly (?:in |back |out )?([\d.]+) m", "trans"), (r"drops ([\d.]+) m", "trans"), (r"rotation of (\d+) degrees|(\d+)° rotation", "roll"), (r"cranes? (?:down|up) ([\d.]+) m", "crane"), (r"(\d+)° orbit|(\d+)-degree orbit", "orbit"),
                      (r"(\d+)° tilt|tilts? (\d+)°", "tilt"), (r"(\d+)° whip-pan|(\d+)-degree whip", "whip")):
        for mm in re.finditer(pat, w):
            mv.append((kind, float(next(g for g in mm.groups() if g))))
    if "z0" in s and "z1" in s and not any(k == "crane" for k, _ in mv): mv.append(("crane", abs(s["z0"] - s["z1"])))
    s["moves"] = mv; s["locked"] = bool(re.search(r"(?i)\blocked\b|handheld", w)) and not mv
    return s

def guess_subjects(w, cfg):
    want = []; wl = w.lower()
    for a in cfg.get("actors", {}):
        keys = {"smiley": r"smiley|antagonist|\bhis sphere|\bhim\b", "mira": r"mira|\bher\b", "theo": r"theo", "lawyer": r"lawyer"}.get(a, a)
        m = re.search(keys, wl)
        if m and not re.search(r"(" + keys + r")[^,;.]{0,25}out of frame", wl): want.append(a + ".head")
    for p in cfg.get("props", {}):
        base = p.split("_")[0]
        if base in ("case", "tablet", "laptop", "envelope", "photo") and base in wl: want.append(p)
    return want

def table_top(S):
    for b in S["boxes"]:
        if b["base"] in ("table_top", "table"): lo, hi = box_aabb(b); return hi[2]
    return None

# ---------- the run
def run(slug, table=False, only=None, quiet=False):
    P, cov, cfg, S, cams, rules, bshots = load(slug)
    R = {k: [] for k in ("shots", "room", "frame", "side", "move", "height", "body", "props")}; W = []; rows = []
    if any(w.endswith(".face") or ".face@" in w or ".face^" in w for v in S["see"].values() for w in v["want"]): R["face"] = []
    shot2cam = {n: cid for cid, c in cams.items() for n in c["shots"]}
    tt = table_top(S)
    for b in S.get("bad", []): R["shots"].append(f"unparsed BLOCKOUT row: {b}")
    gens = [n for n, s in bshots.items() if s["gen"]]
    checked = {k: 0 for k in R}
    for n in gens:
        checked["shots"] += 1
        if not cfg.get("shots", {}).get(n): R["shots"].append(f"S{n}: generated shot has no camera in animatic.json"); continue
        if n not in shot2cam: R["shots"].append(f"S{n}: no coverage camera line names this shot")
    for n, c in sorted(cfg.get("shots", {}).items(), key=lambda kv: int(kv[0])):
        if only and n != only: continue
        if not c or "p0" not in c: continue   # null entry (an insert / card)
        bs = bshots.get(n, {}); cid = shot2cam.get(n, "?"); words = cams.get(cid, {}).get("words", "")
        ta, tb = bs.get("a", 0), bs.get("b", 0)
        c0, c1 = Cam(c["p0"], c["t0"], c["lens"]), Cam(c["p1"], c["t1"], c["lens"])
        if c.get("orbit"):
            o = c["orbit"]; a1 = o["a1"] * D2R; c1 = Cam([o["c"][0] + o["r"] * math.cos(a1), o["c"][1] + o["r"] * math.sin(a1), c["p1"][2]], c["t1"], c["lens"])
            a0 = o["a0"] * D2R; c0 = Cam([o["c"][0] + o["r"] * math.cos(a0), o["c"][1] + o["r"] * math.sin(a0), c["p0"][2]], c["t0"], c["lens"])
        tag = f"S{n} {cid}"
        # shots: lens + CAM row
        checked["shots"] += 1
        if bs.get("lens") and bs["lens"] != c["lens"]: R["shots"].append(f"{tag}: lens {c['lens']} mm, brief says {bs['lens']} mm")
        cr = S["cams"].get(cid)
        if cr and n == (cams.get(cid, {}).get("shots") or [n])[0] and (norm(sub(cr["p"], c0.p)) > .06 or abs(cr["lens"] - c["lens"]) > .1):
            R["shots"].append(f"{tag}: CAM row {cr['p']} / {cr['lens']} mm differs from animatic p0 {[round(v, 2) for v in c0.p]} / {c['lens']} mm (Blender render != animatic)")
        # room
        checked["room"] += 1
        for lab, cm, tm in (("start", c0, ta + .01), ("end", c1, tb - .01)):
            if S["rooms"] and not any(r["x"][0] <= cm.p[0] <= r["x"][1] and r["y"][0] <= cm.p[1] <= r["y"][1] and r["z"][0] <= cm.p[2] <= r["z"][1] for r in S["rooms"]):
                R["room"].append(f"{tag}: camera {lab} {[round(v, 2) for v in cm.p]} outside every ROOM")
            for b in S["boxes"]:
                lo, hi = box_aabb(b)
                if inside(cm.p, lo, hi) and b["base"] not in cfg.get("set_override", []): R["room"].append(f"{tag}: camera {lab} inside '{b['name']}'")
            for an, a in cfg.get("actors", {}).items():
                bd = actor_body(a, tm)
                if norm(sub(cm.p, bd["head"])) < bd["headR"] + .08 or norm(sub(cm.p, bd["torso"])) < bd["torsoR"] + .05: R["room"].append(f"{tag}: camera {lab} inside {an}")
        # side + heading
        sp = words_spec(words, tt) if words else {}
        if words and not sp.get("moves") and bs.get("move"):          # coverage names no move: take the brief's move column
            sp["moves"] = words_spec(bs["move"], tt)["moves"]; sp["locked"] = sp["locked"] or bool(re.search(r"(?i)\blocked\b|handheld", bs["move"]))
        checked["side"] += 1
        want = rules.get(cid)
        for lab, cm in (("start", c0), ("end", c1)):
            if abs(cm.f[2]) > .99999: R["side"].append(f"{tag}: {lab} aim dead vertical, frame has no up (aim 2 cm north of the target)")
        exp = sp.get("dir")
        if want and want != "DOWN" and want in COMPASS: exp = COMPASS[want]
        cm_dir = c1 if any(k == "whip" for k, _ in sp.get("moves", [])) else c0
        if exp == "DOWN":
            if cm_dir.pitch() > -60: R["side"].append(f"{tag}: words say top-down, pitch is {cm_dir.pitch():.0f}°")
            elif abs(math.degrees(math.atan2(cm_dir.u[0], cm_dir.u[1]))) > 30:
                R["side"].append(f"{tag}: top-down frame top points {math.degrees(math.atan2(cm_dir.u[0], cm_dir.u[1])) % 360:.0f}° (Screen rules: NORTH at the top)")
        elif exp is not None:
            dh = (cm_dir.heading() - exp + 180) % 360 - 180
            if abs(dh) > 35: R["side"].append(f"{tag}: heading {cm_dir.heading():.0f}°, words/Screen rules say {exp:.0f}° ({dh:+.0f}°)")
        pt = sp.get("pitch")
        if pt == "up" and c0.pitch() < -3: R["side"].append(f"{tag}: words say looking UP, start pitch {c0.pitch():.0f}°")
        if pt == "down" and c0.pitch() > 3: R["side"].append(f"{tag}: words say looking DOWN, start pitch {c0.pitch():.0f}°")
        # height
        checked["height"] += 1
        if "z0" in sp and abs(c0.p[2] - sp["z0"]) > .12: R["height"].append(f"{tag}: start height {c0.p[2]:.2f} m, words {sp['z0']:.2f} m")
        if "z1" in sp and abs(c1.p[2] - sp["z1"]) > .12: R["height"].append(f"{tag}: end height {c1.p[2]:.2f} m, words {sp['z1']:.2f} m")
        if "from" in sp:
            subj = (S["see"].get(n, {}).get("want") or guess_subjects(words, cfg) or [None])[0]
            pp = part_pos(cfg, subj.split("@")[0].split("^")[0], ta) if subj else None
            if pp:
                d = min((math.hypot(cm.p[0] - pp["c"][0], cm.p[1] - pp["c"][1]) for cm in (c0, c1)), key=lambda v: abs(v - sp["from"]))
                if abs(d - sp["from"]) > .25 * sp["from"] + .05: R["height"].append(f"{tag}: {d:.2f} m from {subj.split('@')[0]}, words {sp['from']} m")
        # move
        checked["move"] += 1
        for kind, v in sp.get("moves", []):
            if kind == "trans": got = norm(sub(c1.p, c0.p)); unitw = "m"
            elif kind == "crane": got = abs(c1.p[2] - c0.p[2]); unitw = "m"
            elif kind == "orbit":
                ctr = c["orbit"]["c"] if c.get("orbit") else lerp(c["t0"], c["t1"], .5)
                a0 = math.atan2(c0.p[1] - ctr[1], c0.p[0] - ctr[0]); a1 = math.atan2(c1.p[1] - ctr[1], c1.p[0] - ctr[0])
                got = abs(math.degrees((a1 - a0 + math.pi) % (2 * math.pi) - math.pi)); unitw = "°"
            elif kind == "tilt": got = abs(c1.pitch() - c0.pitch()); unitw = "°"
            elif kind == "roll": got = math.degrees(math.acos(max(-1, min(1, dot(c0.u, c1.u))))); unitw = "°"
            else: got = math.degrees(math.acos(max(-1, min(1, dot(c0.f, c1.f))))); unitw = "°"
            tol = max(.25 * v, .05 if unitw == "m" else 5)
            if abs(got - v) > tol: R["move"].append(f"{tag}: {kind} {got:.2f}{unitw}, words {v:g}{unitw} (+-25 %)")
        if sp.get("moves") == [] and not sp.get("locked") and words and norm(sub(c1.p, c0.p)) > .05 and not c.get("orbit"):
            W.append(f"{tag}: camera moves {norm(sub(c1.p, c0.p)):.2f} m but the words name no move")
        # frame
        see = S["see"].get(n); guessed = see is None
        want_l = see["want"] if see else guess_subjects(words, cfg); avoid = see["avoid"] if see else []
        checked["frame"] += 1; cells = []
        for w in want_l:
            m = re.match(r"([\w.]+)(\^[01])?((?:@[LRTB]){0,2})$", w)
            if not m: R["frame"].append(f"{tag}: bad SEE token {w}"); continue
            nm, when, side = m.group(1), m.group(2), m.group(3)
            face = nm.endswith(".face")
            if face: nm = nm[:-5] + ".head"
            for lab, cm, tm in (("start", c0, ta + .05), ("end", c1, tb - .05)):
                if when and when != ("^0" if lab == "start" else "^1"): continue
                L = look(cfg, S, cm, nm, tm)
                if L is None: R["frame"].append(f"{tag}: unknown subject '{nm}'"); break
                cells.append((nm, lab, L))
                if not L["ok"]:
                    why = f"hidden by {L['blk']}" if L["blk"] else (f"off frame at x {L['x']:.0f}% y {L['y']:.0f}%" if L["x"] is not None else "behind the camera")
                    R["frame"].append(f"{tag}: {nm} not seen at {lab} ({why}, {L['dist']:.1f} m)" + (" [guessed from words]" if guessed else ""))
                elif side and L["x"] is not None:
                    bad = any({"@L": L["x"] > 50, "@R": L["x"] < 50, "@T": L["y"] > 50, "@B": L["y"] < 50}[sd] for sd in re.findall(r"@[LRTB]", side))
                    if bad: R["frame"].append(f"{tag}: {nm} should be frame {side[1]} at {lab}, is at x {L['x']:.0f}% y {L['y']:.0f}%")
                if face and "face" in R:
                    fa = face_angle(cfg, nm.split(".")[0], tm, cm.p, bs.get("who", ""))
                    cells.append((nm.split(".")[0] + ".face", lab, dict(ok=fa <= 75, x=None, y=None, dist=fa, blk=None, face=True)))
                    if fa > 75: R["face"].append(f"{tag}: {nm.split('.')[0]}'s face points {fa:.0f} deg away from the lens at {lab} (> 75: profile or back of head)")
        for nm in avoid:
            for lab, cm, tm in (("start", c0, ta + .05), ("end", c1, tb - .05)):
                L = look(cfg, S, cm, nm, tm)
                if L and L["ok"] and L["x"] is not None and 5 < L["x"] < 95: R["frame"].append(f"{tag}: {nm} should be OUT of frame, is in at {lab} (x {L['x']:.0f}%)")
        # body: limbs near the lens
        checked["body"] += 1
        for lab, cm, tm in (("start", c0, ta + .05), ("end", c1, tb - .05)):
            for an, a in cfg.get("actors", {}).items():
                bd = actor_body(a, tm)
                for sname, A_, B_, rad, ln, kind in bd["segs"]:
                    if kind != "arm": continue
                    mid = lerp(A_, B_, .5); sx, sy, zc = cm.proj(mid)
                    if sx is None or not (0 <= sx <= 100 and 0 <= sy <= 100): continue
                    if zc < .8 and 2 * rad / zc / (2 * cm.th) > .3: R["body"].append(f"{tag}: {an} {sname} fills {200 * rad / zc / (2 * cm.th):.0f} % of frame width at {lab} ({zc:.2f} m from the lens)")
        rows.append((n, cid, c, words, cells, sp))
    # body: poses (once per actor, at every key time)
    for an, a in cfg.get("actors", {}).items():
        checked["body"] += 1
        ts = sorted(set([k[0] for k in a["keys"]] + [k[0] for s in a.get("hands", {}).values() for k in s]))
        for tm in ts:
            b = actor_body(a, tm); H = a["height"]
            if b["legacy"]:
                if b["z"] < .3 and abs(b["bend"]) > 30: R["body"].append(f"{an} t={tm}: legacy stand-in folded {b['bend']:.0f}° at the hip on straight standing legs (a seated person reads as lying on the table); use pose 'seated'|'stand'"); break
                for s in "LR":
                    if dot(sub(b["hand" + s], b["sh" + s]), b["fwd"]) < -.1: R["body"].append(f"{an} t={tm}: arm{s} points backward ({dot(sub(b['hand' + s], b['sh' + s]), b['fwd']):.2f} m behind the shoulder)"); break
                continue
            for s in "LR":
                if b["reach" + s] > 1.02: R["body"].append(f"{an} t={tm}: hand{s} target {b['reach' + s] * 100:.0f} % of arm reach (arm stretched past human length)")
            for sname, A_, B_, rad, ln, kind in b["segs"]:
                lim = {"upper": .2, "fore": .19, "thigh": .26, "shin": .32}[re.sub(r"[LR]$", "", sname)] * H + .03
                if norm(sub(B_, A_)) > lim + .01: R["body"].append(f"{an} {sname} {norm(sub(B_, A_)):.2f} m > {lim:.2f} m human limit")
            if a.get("pose") == "seated" and not (0.9 <= b["head"][2] <= 1.4): R["body"].append(f"{an} t={tm}: seated head centre at {b['head'][2]:.2f} m (0.9-1.4 expected)")
    # props
    tmax = max([s["b"] for s in bshots.values()] or [80])
    for r in S["at"]:
        checked["props"] += 1
        for tm in [r["t"][0] + (r["t"][1] - r["t"][0]) * k / 8 for k in range(9)]:
            pp = part_pos(cfg, r["name"], tm)
            if pp is None: R["props"].append(f"AT {r['name']}: unknown"); break
            bad = [ax for i, ax in enumerate("xyz") if ax in r["rng"] and not (r["rng"][ax][0] - .005 <= pp["c"][i] <= r["rng"][ax][1] + .005)]
            if bad: R["props"].append(f"AT {r['name']} t={tm:.1f}: at {[round(v, 2) for v in pp['c']]}, outside {' '.join(ax + str(r['rng'][ax]) for ax in bad)}"); break
    for r in S["near"]:
        checked["props"] += 1
        for tm in [r["t"][0] + (min(r["t"][1], tmax) - r["t"][0]) * k / 12 for k in range(13)]:
            A_, B_ = part_pos(cfg, r["a"], tm), part_pos(cfg, r["b"], tm)
            if not A_ or not B_: R["props"].append(f"NEAR {r['a']} {r['b']}: unknown name"); break
            if norm(sub(A_["c"], B_["c"])) > r["d"]: R["props"].append(f"NEAR {r['a']}-{r['b']} t={tm:.1f}: {norm(sub(A_['c'], B_['c'])):.2f} m > {r['d']} m"); break
    # arc (warning)
    for n, cid, c, words, cells, sp in rows:
        see = S["see"].get(n)
        if not see or not see["want"]: continue
        first = re.match(r"([\w]+)\.head", see["want"][0])
        if not first: continue
        for a in S["arc"]:
            if a["actor"] == first.group(1) and a["s0"] <= int(n) <= a["s1"]:
                cm = Cam(c["p0"], c["t0"], c["lens"])
                if not (a["z"][0] - .05 <= cm.p[2] <= a["z"][1] + .05): W.append(f"S{n} {cid}: ARC {a['actor']} shots {a['s0']}-{a['s1']} wants {a['z'][0]}-{a['z'][1]} m, camera {cm.p[2]:.2f} m")
                if a["dir"] == "up" and cm.pitch() < -2: W.append(f"S{n} {cid}: ARC wants looking UP at {a['actor']}, pitch {cm.pitch():.0f}°")
                if a["dir"] == "down" and cm.pitch() > 2: W.append(f"S{n} {cid}: ARC wants looking DOWN at {a['actor']}, pitch {cm.pitch():.0f}°")
    if not S["see"]: W.append("no SEE rows: frame subjects were guessed from the camera words (write SEE S<n> rows)")
    if not S["rooms"]: W.append("no ROOM rows: camera-in-room check skipped")
    if table or only:
        print("| shot | cam | lens | p0 -> p1 (m) | subject: start x,y % dist m / end |")
        print("|---|---|---|---|---|")
        for n, cid, c, words, cells, sp in rows:
            by = {}
            for nm, lab, L in cells: by.setdefault(nm, {})[lab] = L
            fmt = lambda L: (f"{'ok' if L['ok'] else 'AWAY'} {L['dist']:.0f}deg" if L.get("face") else (("in " if L["ok"] else "OUT ") + (f"{L['x']:.0f},{L['y']:.0f}" if L["x"] is not None else "behind") + f" {L['dist']:.1f}" + (f" ({L['blk']})" if L["blk"] and not L["ok"] else "")))
            cell = "; ".join(f"{nm}: " + " / ".join(fmt(v[k]) for k in ("start", "end") if k in v) for nm, v in by.items())
            print(f"| {n} | {cid} | {c['lens']} | {[round(v, 2) for v in c['p0']]} -> {[round(v, 2) for v in c['p1']]} | {cell} |")
    fails = sum(len(v) for v in R.values())
    if not quiet:
        print(f"blockcheck {slug}: {len(rows)} shots, {len(cfg.get('actors', {}))} actors")
        for k, v in R.items():
            print(f"  {k:7s} {'PASS' if not v else 'FAIL'} ({len(v)} issue{'s' if len(v) != 1 else ''})")
            cap = 999 if "--all" in sys.argv else 12
            for e in v[:cap]: print(f"     - {e}")
            if len(v) > cap: print(f"     ... +{len(v) - 12} more")
        for w in W[:10]: print(f"  WARN {w}")
        if len(W) > 10: print(f"  WARN ... +{len(W) - 10} more")
    return R, W, rows

if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    only = sys.argv[sys.argv.index("--shot") + 1] if "--shot" in sys.argv else None
    for k in ("cov", "anim"):
        if "--" + k in sys.argv: OVR[k] = os.path.abspath(sys.argv[sys.argv.index("--" + k) + 1])
    R, W, _ = run(sys.argv[1], table="--table" in sys.argv, only=only)
    sys.exit(1 if any(R.values()) else 0)
