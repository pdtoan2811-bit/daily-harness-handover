"""Stage: the one source of numbers for a blockout (generalised from the Follow-The-Creator stage.py).
Metres, x = EAST, y = NORTH, z = UP. Writes animatic.json AND coverage.md rows (## BLOCKOUT, camera lines, optional PEOPLE /
REFERENCE MAP / INTERACTIONS) so blockcheck and covcheck read the same numbers the animatic plays."""
import os, sys, json, math, re, glob
KIT = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(KIT, ".."))
if os.path.join(ROOT, "tools") not in sys.path: sys.path.insert(0, os.path.join(ROOT, "tools"))
import blockcheck as BC
D2R = math.pi / 180
FAR = [0, 0, -9, 0, 0, 0]          # parking spot for a prop that is not in the shot
def fmt(v): return " ".join(f"{x:g}" for x in v)
def r3(v): return [round(x, 3) for x in v]
def orbit_p(c, r, a, z): return [round(c[0] + r * math.cos(a * D2R), 3), round(c[1] + r * math.sin(a * D2R), 3), z]
def off(p, d): return [round(p[i] + d[i], 3) for i in range(3)]
def tilt_from(p, end, deg):
    """start aim for a tilt of `deg` ENDING on `end` (deg > 0 tilts DOWN onto end; < 0 tilts UP onto end)."""
    d = [end[i] - p[i] for i in range(3)]; L = math.sqrt(sum(v * v for v in d)); hz = math.hypot(d[0], d[1])
    pe = math.atan2(d[2], hz) + deg * D2R; h = math.atan2(d[1], d[0])
    return [round(p[0] + L * math.cos(pe) * math.cos(h), 3), round(p[1] + L * math.cos(pe) * math.sin(h), 3), round(p[2] + L * math.sin(pe), 3)]

COMPASS16 = ["NORTH", "NORTH-NORTH-EAST", "NORTH-EAST", "EAST-NORTH-EAST", "EAST", "EAST-SOUTH-EAST", "SOUTH-EAST", "SOUTH-SOUTH-EAST", "SOUTH",
             "SOUTH-SOUTH-WEST", "SOUTH-WEST", "WEST-SOUTH-WEST", "WEST", "WEST-NORTH-WEST", "NORTH-WEST", "NORTH-NORTH-WEST"]
def compass(p, aim):
    """16-point compass word (0 = NORTH = +y, 90 = EAST = +x) of the horizontal look direction p -> aim."""
    return COMPASS16[int(round((math.degrees(math.atan2(aim[0] - p[0], aim[1] - p[1])) % 360) / 22.5)) % 16]
def describe(p0, t0, p1, t1, lens, orbit=None, shake=None):
    """words the blockcheck can verify, GENERATED from the numbers: 'looking WEST and DOWN, 1.0 m high, 35 mm, track 2.0 m'.
    A preset or cam() given a lead starting with '@' gets `lead; describe(...)`, so the words can never disagree with the camera."""
    d = [t0[i] - p0[i] for i in range(3)]; hz = math.hypot(d[0], d[1]); pitch = math.degrees(math.atan2(d[2], hz))
    dirw = "looking DOWN" if pitch < -75 else f"looking {compass(p0, t0)}" + (" and UP" if pitch > 12 else " and DOWN" if pitch < -12 else "")
    out = f"{dirw}, {p0[2]:.1f} m high, {lens:g} mm"; dv = [p1[i] - p0[i] for i in range(3)]; run = math.sqrt(sum(v * v for v in dv))
    if orbit: out += f", {abs(orbit['a1'] - orbit['a0']):.0f}° orbit at {orbit['r']:g} m radius"
    elif run > 0.05:
        f = [d[0] / (hz or 1e-9), d[1] / (hz or 1e-9)]; along = dv[0] * f[0] + dv[1] * f[1]; lat = abs(dv[0] * -f[1] + dv[1] * f[0]); vert = abs(dv[2])
        if vert > max(abs(along), lat): out += f", crane {'up' if dv[2] > 0 else 'down'} {vert:.1f} m"
        elif abs(along) >= lat: out += f", {'push in' if along > 0 else 'pull back'} {abs(along):.1f} m"
        else: out += f", track {run:.1f} m"
    else:
        d1 = [t1[i] - p0[i] for i in range(3)]; p1_ = math.degrees(math.atan2(d1[2], math.hypot(d1[0], d1[1]))); dp = abs(p1_ - pitch)
        if dp > 3: out += f", {dp:.0f}° tilt"
        elif max(abs(t1[i] - t0[i]) for i in range(3)) < 0.02 and not shake: out += ", locked"
    return out
def load_json(*p): return json.load(open(os.path.join(KIT, *p), encoding="utf-8"))

class Actor:
    """keys [t,x,y,z,yaw,bend]; hand targets per side: ("rest",) | ("rel", fwd, left, up) | ("w", x, y, z)."""
    def __init__(s, st, name, **kw): s.st = st; s.name = name; s.d = kw; s.keys = []; s.hs = {"L": [], "R": []}; st.actors[name] = s
    def at(s, t, x, y, z=0, yaw=0, bend=0): s.keys.append([t, x, y, z, yaw, bend]); return s
    def hand(s, t, side, spec): s.hs[side].append((t, tuple(spec))); return s
    def both(s, t, spec): return s.hand(t, "L", spec).hand(t, "R", spec)
    def sit(s, seat_drop=-0.42): return seat_drop       # seated = a standing figure lowered onto the seat (legs hidden in the bench)
    def _body(s, t):
        d = dict(s.d, keys=sorted(s.keys)); d.pop("hands", None); return BC.actor_body(d, t)
    def hand_world(s, t, side, spec):
        b = s._body(t); H = s.d["height"]; sg = 1 if side == "L" else -1
        x, y, z, yaw = BC.sample(sorted(s.keys), t)[:4]; f = b["fwd"]; l = b["left"]
        if spec[0] == "rest":
            Lu, Lf = .186 * H, .146 * H + .04; sh = b["sh" + side]
            return [sh[0] + f[0] * .06 + l[0] * .04 * sg, sh[1] + f[1] * .06 + l[1] * .04 * sg, sh[2] - (Lu + Lf) * .93]
        if spec[0] == "rel": _, ff, ll, up = spec; return [x + f[0] * ff + l[0] * ll, y + f[1] * ff + l[1] * ll, z + up]
        return list(spec[1:4])
    def json(s):
        keys = sorted(s.keys); out = dict(s.d, keys=keys)
        if any(s.hs.values()):
            hands = {}
            for side in "LR":
                specs = sorted(s.hs[side], key=lambda q: q[0]) or [(0, ("rest",))]
                ts = sorted(set([k[0] for k in keys] + [q[0] for q in specs])); ks = []
                for t in ts:
                    sp = [q for q in specs if q[0] <= t + 1e-9]; sp = (sp[-1] if sp else specs[0])[1]
                    ks.append([round(t, 3)] + [round(v, 3) for v in s.hand_world(t, side, sp)])
                hands[side] = ks
            out["hands"] = hands
        return out
    def body(s, t): return BC.actor_body(s.json(), t)
    def head(s, t): return r3(s.body(t)["head"])
    def handpos(s, side, t): return r3(s.body(t)["hand" + side])

class Scene:
    """a placed library scene: world = origin + local. .P(name) = a named anchor in world metres; .pt(x,y,z) = local -> world."""
    def __init__(s, d, ox, oy): s.d = d; s.ox = ox; s.oy = oy; s.name = d["scene"]
    def pt(s, x, y, z=0): return [round(x + s.ox, 4), round(y + s.oy, 4), z]
    def P(s, name): a = s.d["anchors"][name]; return s.pt(*a)

class Stage:
    def __init__(s, project_dir, brief="brief.md", fps=12, size=(432, 768), note="", faceless=True):
        s.P = os.path.abspath(project_dir); s.slug = os.path.basename(s.P); s.HERE = os.path.join(s.P, "assets", "blockout")
        s.brief = brief; s.fps = fps; s.size = list(size); s.note = note
        s.SET = []; s.rooms = []; s.room_boxes = []; s.lights = []; s.actors = {}; s.props = {}; s.cams = []; s.holo = []
        s.see = {}; s.avoid = {}; s.at_rules = []; s.arc = []; s.scenes = {}; s.extra_sections = {}; s.presets = {}
        h = load_json("house.json"); s.look = dict(h["look"]); s.look.update(faceless=True) if faceless else None; s.shades = dict(h["shades"]); s.cast_lib = load_json("cast.json")
    # --- set
    def box(s, n, c, sz, m, rot=None, rep=None): s.SET.append(("BOX", n, c, sz, m, rot, rep))
    def cyl(s, n, c, r, d, m, rot=None, rep=None): s.SET.append(("CYL", n, c, [r, d], m, rot, rep))
    def ball(s, n, c, r, m, rep=None): s.SET.append(("BALL", n, c, [r], m, None, rep))
    def scene(s, name, ox=None, oy=0, rename=None):
        """add a library scene (kit3d/scenes/<name>.json) with its local origin at world (ox, oy); returns a Scene."""
        d = load_json("scenes", name + ".json"); ox = d["ox"] if ox is None else ox; sc = Scene(d, ox, oy); s.scenes[name] = sc
        for p in d["pieces"]:
            c = [round(p["c"][0] + ox, 4), round(p["c"][1] + oy, 4), p["c"][2]]; n = (rename or {}).get(p["n"], p["n"])
            if p["k"] == "BOX": s.box(n, c, p["s"], p["m"], p.get("rot"), p.get("rep"))
            elif p["k"] == "CYL": s.cyl(n, c, p["r"], p["d"], p["m"], p.get("rot"), p.get("rep"))
            else: s.ball(n, c, p["r"], p["m"], p.get("rep"))
        rb = d["room_box"]; s.rooms.append(f"ROOM {d['room']} | {fmt([rb[0][0] + ox, rb[0][1] + ox])} | {fmt([rb[1][0] + oy, rb[1][1] + oy])} | {fmt(rb[2])}")
        s.room_boxes.append((d["room"], [rb[0][0] + ox, rb[0][1] + ox], [rb[1][0] + oy, rb[1][1] + oy], rb[2]))
        for l in d["lights"]: s.lights.append([round(l[0] + ox, 4), round(l[1] + oy, 4)] + l[2:])
        return sc
    def room_at(s, p, pad=0.25):
        """name of the ROOM that holds point p (inset by pad m), or None: a camera outside every room fails blockcheck."""
        for n, xs, ys, zs in s.room_boxes:
            if xs[0] + pad <= p[0] <= xs[1] - pad and ys[0] + pad <= p[1] <= ys[1] - pad and zs[0] <= p[2] <= zs[1]: return n
        return None
    # --- people
    def cast(s, key, name=None, **over):
        """a house cast rig (kit3d/cast.json) as an Actor; over= overrides any look key (height, skin ...)."""
        d = dict(s.cast_lib[key]); d.update(over); return Actor(s, name or key, **d)
    def actor(s, name, **look): return Actor(s, name, **look)
    # --- props / holo
    def prop(s, n, size, color, keys, **kw): s.props[n] = dict(size=size, color=color, keys=keys, **kw)
    # --- cameras (presets in cams.py call this)
    def cam(s, n, cid, words, lens, p0, t0, p1=None, t1=None, **kw):
        """words starting with '@' = a lead only: 'lead; looking DIR, H m high, N mm, move' is generated from the numbers (never disagrees with them)."""
        if words.startswith("@"): words = describe(p0, t0, p1 or p0, t1 or t0, lens, kw.get("orbit"), kw.get("shake")) + ("; " + words[1:].strip() if words[1:].strip() else "")
        s.cams.append((str(n), cid, words, lens, p0, t0, p1 or p0, t1 or t0, kw))
    def drop_cam(s, n): s.cams[:] = [c for c in s.cams if c[0] != str(n)]
    # --- checks that the blockcheck reads
    def see_(s, n, want, avoid=None): s.see[str(n)] = want; (avoid and s.avoid.__setitem__(str(n), avoid))
    # --- the other coverage.md sections covcheck wants, emitted from the same source
    def people(s, rows):
        """rows: {actor: (pose words, handedness)} -> '## PEOPLE' (covcheck wants poses and handedness: 'RIGHT-handed')."""
        s.extra_sections["PEOPLE"] = "\n".join(f"- {n}: {p}; {h}." for n, (p, h) in rows.items())
    def interaction(s, iid, obj, rest, grip, force, stays, end):
        """one hand-object action -> '- I<n> ... REST: GRIP: FORCE: STAYS: END:' under '## INTERACTIONS' (covcheck: all five keys)."""
        s.extra_sections["INTERACTIONS"] = (s.extra_sections.get("INTERACTIONS", "") + "\n" if "INTERACTIONS" in s.extra_sections else "") + \
            f"- {iid} {obj}. REST: {rest}. GRIP: {grip}. FORCE: {force}. STAYS: {stays}. END: {end}."
    def refmap(s, tag, file, iid=None):
        """'@tag -> file (I1)' under '## REFERENCE MAP' (every @tag a take loads, and every handled object, needs one)."""
        s.extra_sections["REFERENCE MAP"] = (s.extra_sections.get("REFERENCE MAP", "") + "\n" if "REFERENCE MAP" in s.extra_sections else "") + \
            f"- {tag} -> {file}" + (f" ({iid})" if iid else "")
    def prop_sheet(s, file, tags):
        """'PROP SHEET file covers @a @b' (covcheck: handled objects need a props sheet), kept under REFERENCE MAP."""
        s.extra_sections["REFERENCE MAP"] = (s.extra_sections.get("REFERENCE MAP", "") + "\n" if "REFERENCE MAP" in s.extra_sections else "") + f"PROP SHEET {file} covers {' '.join(tags)}"
    # --- emit
    def build(s):
        rows = ["FRAME 9:16"] + s.rooms
        for k, n, c, d, m, rot, rep in s.SET:
            r = f"{k:4s} {n} | {fmt(c)} | {fmt(d)} | {m}"
            if rot: r += f" | rot {fmt(rot)}"
            if rep: r += f" | repeat {rep[0]} {fmt(rep[1:])}"
            rows.append(r)
        shots = {}; lines = []
        for n, cid, words, lens, p0, t0, p1, t1, kw in sorted(s.cams, key=lambda c: int(c[0])):
            shots[n] = dict(lens=lens, p0=p0, t0=t0, p1=p1, t1=t1, move=f"{words.split(', ')[-1]} ({cid})", **kw)
            rows.append(f"CAM  {cid} | {fmt(p0)} | {fmt(t0)} | {lens:g} | sheet"); lines.append(f"- {cid} - {words}. Shot {n}.")
        cfg = {"_": s.note or "3D animatic written by kit3d (edit the stage file, not these keys). Metres, x = EAST, y = NORTH, z = UP.",
               "fps": s.fps, "size": s.size, "brief": s.brief, "actors": {k: a.json() for k, a in s.actors.items()}, "props": s.props, "shots": shots,
               "holo3d": s.holo, "look": dict(s.look, pal=s.shades), "shades": s.shades, "lights": s.lights}
        see_rows = [f"SEE S{n} | {s.see[n]}" + (f" | {s.avoid[n]}" if n in s.avoid else "") for n in sorted(s.see, key=int)]
        return cfg, rows + see_rows + s.at_rules + s.arc, lines
    def write(s, blk_title=None):
        cfg, rows, lines = s.build(); os.makedirs(s.HERE, exist_ok=True)
        json.dump(cfg, open(os.path.join(s.HERE, "animatic.json"), "w"), indent=1)
        cp = os.path.join(s.P, "assets", "coverage.md"); cov = open(cp, encoding="utf-8").read() if os.path.exists(cp) else "# Coverage\n\n"
        CH, CE = "<!-- stage.py: per-shot cameras -->", "<!-- /stage.py: per-shot cameras -->"
        BLK = blk_title or "## BLOCKOUT (metres, x = EAST, y = NORTH, z = UP; floors at z 0; written by kit3d / stage file)"
        cam_block = CH + "\n" + "\n".join(lines) + "\n" + CE
        cov = re.sub(r"^- ([A-H])-C(\d+) looking", lambda m: f"- {m.group(1)} group (approved words, was {m.group(1)}-C{m.group(2)}): looking", cov, flags=re.M)
        if CH in cov: cov = re.sub(re.escape(CH) + r".*?" + re.escape(CE), lambda _: cam_block, cov, flags=re.S)
        elif "Inserts (I: 4, 9, 11" in cov: cov = cov.replace("Inserts (I: 4, 9, 11", cam_block + "\nInserts (I: 4, 9, 11", 1)
        else: cov = cov.rstrip("\n") + "\n\n" + cam_block + "\n"
        blk = BLK + "\n" + "\n".join(rows) + "\n\n"
        if "\n## BLOCKOUT" in cov: cov = re.sub(r"\n## BLOCKOUT[^\n]*\n.*?(?=\n## |\Z)", lambda _: "\n" + blk.rstrip("\n") + "\n", cov, flags=re.S)
        elif "## Blocking decisions for Theo" in cov: cov = cov.replace("## Blocking decisions for Theo", blk + "## Blocking decisions for Theo", 1)
        else: cov = cov.rstrip("\n") + "\n\n" + blk
        for title, body in s.extra_sections.items():     # PEOPLE / REFERENCE MAP / INTERACTIONS emitted from the same source (see emit.py)
            sec = f"## {title}\n{body.rstrip()}\n"
            if re.search(rf"^## {re.escape(title)}\b", cov, re.M): cov = re.sub(rf"^## {re.escape(title)}\b.*?(?=^## |\Z)", lambda _: sec + "\n", cov, flags=re.S | re.M)
            else: cov = cov.rstrip("\n") + "\n\n" + sec
        open(cp, "w", encoding="utf-8").write(cov)
        return cfg
    # --- pass 2: measure with blockcheck's own camera + occlusion model (needs the files written by write())
    def measure(s):
        _, _, cfg2, S2, _, _, bsh = BC.load(s.slug); return cfg2, S2, bsh
    def cams_of(s, cfg2, n, bsh):
        c = cfg2["shots"][n]; c0, c1 = BC.Cam(c["p0"], c["t0"], c["lens"]), BC.Cam(c["p1"], c["t1"], c["lens"])
        if c.get("orbit"):
            o = c["orbit"]; c0 = BC.Cam(orbit_p(o["c"], o["r"], o["a0"], c["p0"][2]), c["t0"], c["lens"]); c1 = BC.Cam(orbit_p(o["c"], o["r"], o["a1"], c["p1"][2]), c["t1"], c["lens"])
        return c0, c1, bsh[n]["a"] + .05, bsh[n]["b"] - .05
    def see_best(s, n, base, candidates):
        """append, to SEE S<n>, the candidate (a crowd member, a board ...) best centred at the shot's start (^0) and end (^1); needs a prior write()."""
        cfg2, S2, bsh = s.measure(); c0, c1, ta, tb = s.cams_of(cfg2, n, bsh); toks = []
        for lab, cm, tt in (("^0", c0, ta), ("^1", c1, tb)):
            best = None
            for b in candidates:
                L = BC.look(cfg2, S2, cm, b, tt)
                if L and L["ok"] and (best is None or abs(L["x"] - 50) < best[0]): best = (abs(L["x"] - 50), b)
            if best: toks.append(best[1] + lab)
        s.see[str(n)] = (s.see.get(str(n), "") + " " + " ".join(toks)).strip()
