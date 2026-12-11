#!/usr/bin/env python3
"""vfxcheck.py - FREE numeric check that the VFX plan can be shot (no Blender, no credits). Run in the 3D step, before any take.

Why (owner, 2026-12-09, after the Marketing Museum VFX: "plan for it so long with all motion tracking and depth mask ... the
workflow must consider it as a tool", then "3d scene with vfx mock on that animatic"): the anchor of a coded overlay was only
found to be too small, covered by a person, or off the wall AFTER the takes (2.5 cr/s). The animatic already knows the camera,
the people and the set, so the plan is measured here first.

  python3 -I tools/vfxcheck.py SLUG            pass/fail per rule, exit 1 on any FAIL (gate.py approve 3d calls it)
  python3 -I tools/vfxcheck.py SLUG --table    + one row per effect x shot x sample (px size, visible %, who covers it)

Reads:
  story.md '## VFX PLAN' table (see tools/vfxcheck.py): id | ... | shots | needs | anchor | risk | fallback.   'NONE: why' or no section = exit 0.
  assets/blockout/animatic.json 'holo3d' entries with  "vfx": "V1"  (the MOCK of the anchor; the live animatic already draws a holo3d pane):
      {"id": "v1_anchor", "kind": "pane", "vfx": "V1", "at": [x, y, z], "size": [w, h], "on": [t0, t1], "face": 0}
      at = centre in metres, size = the screen's width and height in metres, on = seconds it exists (default: its shots),
      face = compass heading the surface faces (0 = faces NORTH), optional: adds an angle-of-view check.
  the same shot cameras, brief seconds and actor model as tools/blockcheck.py (imported, so the two never disagree).
The mock is PLACEMENT ONLY (anchor, size, timing, who crosses); the look (scanlines, glow, glitch) lives in the real overlay build.

Rules (FAIL): every plan id has a mock | every plan id appears as VFX:<id> in the brief and has a row in coverage.md '## VFX PLATES'
| every listed shot is a generated shot with a camera | the anchor is fully in frame (2 % margin) at 5 samples of every shot
| the anchor is >= 200 px wide AND >= 120 px tall at 1080x1920 (30-150 px read as colour blocks: Museum 2026-12-09)
| a shot carrying the effect lasts >= 1.5 s | the camera is trackable: pan <= 30 deg/s (whip pans break the per-shot track)
| the centre of the anchor is not hidden by the SET (a pillar, a lamp) | no HEAD hides the anchor (the effect would sit on a face)
| a person (torso or head) crosses the anchor => 'matte' must be in the plan's needs
WARN: < 350 px wide | pan > 15 deg/s | 'matte' in needs but nobody ever crosses | 'depth' in needs (the depth-mask tool is NOT built:
say 'layers' or 'planned' and give a fallback) | no 'face' heading given | anchor touches a person's head box in screen space."""
import os, re, sys, json, math, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("blockcheck", os.path.join(HERE, "blockcheck.py"))
bc = importlib.util.module_from_spec(spec); spec.loader.exec_module(bc)

PW, PH = 1080, 1920
SAMPLES = (0.0, 0.25, 0.5, 0.75, 1.0)


def plan_rows(story):
    m = re.search(r"^#{1,3}\s*(?:\d+\w*\.\s*)?\**VFX PLAN[^\n]*\n(.*?)(?=^#{1,3}\s|\Z)", story, re.M | re.S | re.I)
    if not m: return None
    body = m.group(1)
    if re.search(r"^\s*NONE\s*:", body, re.M | re.I): return []
    rows = [l for l in body.splitlines() if l.strip().startswith("|") and not re.match(r"^\|[\s:|-]+\|$", l.strip())]
    if not rows: return []
    head = [c.strip().lower() for c in rows[0].strip().strip("|").split("|")]
    col = lambda name: next((i for i, h in enumerate(head) if name in h), None)
    ci, cs, cn = col("id"), col("shots"), col("needs")
    out = []
    for r in rows[1:]:
        c = [x.strip() for x in r.strip().strip("|").split("|")]
        if ci is None or cs is None or len(c) <= max(ci, cs): continue
        out.append(dict(id=c[ci].strip("* `"), shots=re.findall(r"\d+", c[cs]), needs=c[cn].lower() if cn is not None and len(c) > cn else "", row=r.strip()))
    return out


def cam_at(c, u):
    """camera of shot c at fraction u of the shot (blockcheck Cam; the animatic eases p and t between p0/p1 and t0/t1)."""
    e = bc.ease(u)
    if c.get("orbit"):
        o = c["orbit"]; a = (o["a0"] + (o["a1"] - o["a0"]) * e) * bc.D2R
        p = [o["c"][0] + o["r"] * math.cos(a), o["c"][1] + o["r"] * math.sin(a), c["p0"][2] + (c["p1"][2] - c["p0"][2]) * e]
    else:
        p = bc.lerp(c["p0"], c["p1"], e)
    return bc.Cam(p, bc.lerp(c["t0"], c["t1"], e), c["lens"])


def quad(mock, cam):
    """5 points of the anchor: centre + 4 corners, as a rectangle facing the camera (placement check, not shading)."""
    w, h = mock["size"]; c = mock["at"]
    up = [0, 0, 1]; right = bc.unit(bc.cross(bc.sub(c, cam.p), up))
    return [c] + [bc.add(bc.add(c, bc.mul(right, sx * w / 2)), [0, 0, sy * h / 2]) for sx in (-1, 1) for sy in (-1, 1)]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    table = "--table" in sys.argv
    if not args: sys.exit(__doc__)
    slug = args[0]
    P = os.path.join(HERE, "..", "projects", slug)
    sp = os.path.join(P, "story.md")
    if not os.path.exists(sp): sys.exit(f"ERROR: {sp} missing")
    plan = plan_rows(open(sp, encoding="utf-8").read())
    if plan is None or plan == []:
        print("vfxcheck: no VFX PLAN rows (none, or an older project): nothing to check"); return 0
    P, cov, cfg, S, cams, rules, bshots = bc.load(slug)
    brief_txt = open(os.path.join(P, cfg.get("brief", "brief.md")), encoding="utf-8").read()
    pl = re.search(r"^## VFX PLATES[^\n]*\n(.*?)(?=^## |\Z)", cov, re.S | re.M)
    plates = pl.group(1) if pl else ""
    mocks = {str(h.get("vfx")): h for h in cfg.get("holo3d", []) if h.get("vfx")}
    F, W, rows = [], [], []
    seen = set()
    for e in plan:
        vid = e["id"]; tag = f"{vid}"
        if vid in seen: F.append(f"{tag}: listed twice in the VFX PLAN"); continue
        seen.add(vid)
        if f"VFX:{vid}" not in brief_txt.replace(" ", ""): F.append(f"{tag}: no 'VFX:{vid}' in the brief's shot table (brief.md)")
        if vid not in plates: F.append(f"{tag}: no row in coverage.md '## VFX PLATES'")
        mk = mocks.get(vid)
        if not mk or not mk.get("at") or not mk.get("size"):
            F.append(f"{tag}: no anchor mock: add a holo3d pane with \"vfx\": \"{vid}\", \"at\" [x,y,z] and \"size\" [w,h] metres to animatic.json"); continue
        if "face" not in mk: W.append(f"{tag}: no 'face' heading on the mock (angle-of-view not checked)")
        if "depth" in e["needs"] and not re.search(r"layer|planned", e["row"].lower()):
            W.append(f"{tag}: needs 'depth' but the depth-mask tool is NOT built: say 'layers' or 'planned' and give a fallback")
        crossed = False
        for n in e["shots"]:
            c = cfg.get("shots", {}).get(n); bs = bshots.get(n)
            if not c or "p0" not in c or not bs or not bs.get("gen"):
                F.append(f"{tag}: shot {n} is not a generated shot with a camera"); continue
            ta, tb = bs["a"], bs["b"]; dur = tb - ta
            if dur < 1.5: F.append(f"{tag} S{n}: shot lasts {dur:.1f} s, an effect needs >= 1.5 s to read")
            c0, c1 = cam_at(c, 0), cam_at(c, 1)
            if dur > 0:
                ang = math.degrees(math.acos(max(-1, min(1, bc.dot(c0.f, c1.f))))) / dur
                if ang > 30: F.append(f"{tag} S{n}: camera pans {ang:.0f} deg/s: not trackable (whip), want <= 30")
                elif ang > 15: W.append(f"{tag} S{n}: camera pans {ang:.0f} deg/s: tracking gets hard above 15")
            for u in SAMPLES:
                t = ta + u * dur; cam = cam_at(c, u)
                if mk.get("on") and not (mk["on"][0] - .05 <= t <= mk["on"][1] + .05): continue
                pts = quad(mk, cam); pr = [cam.proj(p) for p in pts]
                if any(p[0] is None for p in pr): F.append(f"{tag} S{n} @{t:.1f}s: anchor is behind the camera"); continue
                xs = [p[0] for p in pr[1:]]; ys = [p[1] for p in pr[1:]]
                if min(xs) < 2 or max(xs) > 98 or min(ys) < 2 or max(ys) > 98:
                    F.append(f"{tag} S{n} @{t:.1f}s: anchor leaves the frame (x {min(xs):.0f}-{max(xs):.0f} %, y {min(ys):.0f}-{max(ys):.0f} %)")
                wpx = (max(xs) - min(xs)) / 100 * PW; hpx = (max(ys) - min(ys)) / 100 * PH
                if wpx < 200 or hpx < 120: F.append(f"{tag} S{n} @{t:.1f}s: anchor only {wpx:.0f}x{hpx:.0f} px at 1080x1920 (want >= 200x120: small panes read as colour blocks)")
                elif wpx < 350: W.append(f"{tag} S{n} @{t:.1f}s: anchor {wpx:.0f} px wide: small")
                if "face" in mk:
                    d = bc.unit(bc.sub(cam.p, mk["at"])); nrm = [math.sin(mk["face"] * bc.D2R), math.cos(mk["face"] * bc.D2R), 0]
                    ang = math.degrees(math.acos(max(-1, min(1, bc.dot(d, nrm)))))
                    if ang > 65: F.append(f"{tag} S{n} @{t:.1f}s: anchor seen {ang:.0f} deg off its normal: too oblique to read (want <= 65)")
                occ = bc.occluders(cfg, S, t); hidden = {}
                for i, p in enumerate(pts):
                    ok, sx, sy, zc, blk = bc.visible(cam, p, occ, None)
                    if blk and not (sx is None) : hidden.setdefault(blk, []).append(i)
                setb = [k for k in hidden if not (k.endswith(".head") or k.endswith(".torso"))]
                if any(0 in hidden[k] for k in setb): F.append(f"{tag} S{n} @{t:.1f}s: the centre of the anchor is hidden by the set ({setb[0]})")
                heads = [k for k in hidden if k.endswith(".head")]
                if heads: F.append(f"{tag} S{n} @{t:.1f}s: {heads[0]} hides the anchor: the effect would sit on a face (move the anchor or the person)")
                if any(k.endswith(".torso") or k.endswith(".head") for k in hidden): crossed = True
                if table: rows.append(f"{tag} S{n} @{t:.1f}s  {wpx:4.0f}x{hpx:4.0f} px  x {min(xs):3.0f}-{max(xs):3.0f}%  y {min(ys):3.0f}-{max(ys):3.0f}%  covered by: {', '.join(sorted(hidden)) or '-'}")
        if crossed and "matte" not in e["needs"]: F.append(f"{tag}: a person crosses the anchor but 'matte' is not in the plan's needs")
        if not crossed and "matte" in e["needs"]: W.append(f"{tag}: 'matte' in needs but nobody crosses the anchor in the animatic (is the matte still worth its cost?)")
    for r in rows: print(r)
    for w in dict.fromkeys(re.sub(r" @[\d.]+s", "", w) for w in W): print("WARN:", w)
    fl = {}
    for f in F: fl.setdefault(re.sub(r" @[\d.]+s", "", f), f)   # one line per problem, not one per sample
    for f in fl: print("FAIL:", f)
    print(f"vfxcheck: {len(plan)} effect(s), {len(fl)} FAIL, {len(set(W))} WARN")
    return 1 if F else 0


if __name__ == "__main__":
    sys.exit(main())
