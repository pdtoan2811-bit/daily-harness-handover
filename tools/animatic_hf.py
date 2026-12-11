#!/usr/bin/env python3
"""animatic_hf.py - the 3D animatic as a LIVE Hyperframes composition: three.js renders the blockout set + stand-ins +
every shot camera from the Studio clock (scrub, play, loop), so Theo comments in Hyperframes Studio (comment mode,
fork ~/hyperframes) and a fix is a JSON edit + this script (~1 s), not a Blender render.
owner, 2026-12-06: "it's not something I can preview as UI and comment ... like the current hyperframe and AI making
change more faster".

  python3 -I tools/animatic_hf.py SLUG            -> projects/SLUG/edit/hf_animatic/index.html (+ hyperframes.json, package.json)
  python3 -I tools/studio.py SLUG --dir hf_animatic --port 3016     open it in Studio with comment mode

Reads the same sources as tools/animatic.py: assets/coverage.md '## BLOCKOUT' (the set), assets/blockout/animatic.json
(actors, props, shot cameras), brief.md (shot times, lines), edit/inserts.json (insert labels).
Comment targets: every shot is a clip (S<n>, camera, lens); every actor and prop has a tag element (#tag-mira ...)
that follows it on screen, so a comment names who/what, the shot and the second. Fix -> edit animatic.json -> rerun.
OPT-IN looks (animatic.json keys; nothing changes for a project that does not set them; 2026-12-08, Marketing Museum "background glow not too dark, faces talking, hologram panes"):
  look   {bg, fog, fogd, sky, ground, amb, pal:{set material: "#hex"}, strips:[[x0, x1, y, z, "#hex", emissive]]}   brighter world + glowing cove strips
  lights [[x, y, z, "#hex", intensity, distance]]                                                                   extra point lights
  faces  true            white eyes + pupils, brows, nose, a mouth that opens while that actor speaks (SHOTS carry who), blinking, a small nod,
                         heads turn toward the partner (speaker<->listener) or the smiley, clamped to faces_turn deg (default 50) from the body
  actor "gaze"   [[t, "actor"|"prop"|"holo3d id"|[x,y,z]], ...]  (with faces) the head looks at that target from t on (yaw AND pitch), overrides the auto turn
  look.faceless true     (2026-12-09, kit3d) no eye dots on the blank heads (house rule: faces are never modelled); Smiley keeps his plain circle + two dots + curve
  actor "stride" true    legs step while the actor moves (feet swing along the walk, ~1.9 steps/s, scaled by speed); same maths in blockcheck.py
  actor "holo"   "#hex"  a translucent glowing hologram figure (body, arms, legs in that colour; the head keeps its own colour, see-through)
  prop key value "ear"   the prop sits at that actor's LEFT ear (p.follow), e.g. an earbud; "hand" (p.hand) to take it out
  holo3d [{id, kind: dome|pane|motes, at [x,y,z] | keys [[t,x,y,z]], yaw, tilt, size [w,h] | r, tex, color, opacity, fade [[t,o]], spin [[t,deg]], on [t0,t1], pulse}]
         translucent hologram objects in the 3D world (additive light, canvas-drawn shapes: no readable words), e.g. plinth domes, panes, the engine, a dial
  brief  "brief.folded.md"  (+ "inserts": "edit/inserts.json.folded") read the shot list (and its inserts) from these files instead of brief.md / edit/inserts.json (a proposed shot list previewed before approval; remove the key once approved)
  set_hide {"<set row name>#<instance>": [t0, t1]} (opt-in, 2026-12-08 vref-B): hide one instance of a (repeated) set row in that window only
  holo3d pane "back" ["#tint", opacity, "#rim", px] (opt-in, 2026-12-08 vref-A): tint behind the additive pane + a solid rim, so it reads on a white wall
  holo3d extras (2026-12-08 fold): kind "ring" (a torus in the pane plane), "scale" [[t, sw, sh]] keys (inner scale; ring: uniform), tex banner0|bar|jar|wallet|door|adtile|smpane|rivpane
  edit/inserts.json  "<n>": {"holo": {"kind": "banner|flatline|shop|coins|late|dark|motes|variants|warm|wordmark", "title": "..."}} + animatic.json
         "holo_script" (default edit/_3d-redo/holo-panes.draft.js): that insert shot becomes a GSAP-seekable coded hologram pane;
         holo "svg": a brand SVG file inlined (svg_inline) · animatic.json "holo_fonts" [[family, style, weight, path]] embedded as data URIs
Coordinates match Blender: z-up (camera.up = +Z), Euler order ZYX (= Blender XYZ), lens on the frame HEIGHT (a full-frame camera turned on its side: 36 mm across the 9:16 height)."""
import os, re, sys, json, html
HERE = os.path.dirname(os.path.abspath(__file__))
if len(sys.argv) < 2: sys.exit(__doc__)
slug = sys.argv[1]; P = os.path.join(HERE, "..", "projects", slug); B = os.path.join(P, "assets", "blockout")
OUT = os.path.join(P, "edit", "hf_animatic"); os.makedirs(OUT, exist_ok=True)
cfg = json.load(open(os.path.join(B, "animatic.json")))
cov = open(os.path.join(P, "assets", "coverage.md"), encoding="utf-8").read()
m = re.search(r"^## BLOCKOUT[^\n]*\n(.*?)(?=^## |\Z)", cov, re.S | re.M)
def f(s): return [float(x) for x in s.split()]
setrows = []
for l in (m.group(1).splitlines() if m else []):
    mm = re.match(r"\s*(BOX|CYL|BALL)\s+(.*)", l)
    if not mm: continue
    parts = [p.strip() for p in mm.group(2).split("|")]
    o = dict(k=mm.group(1), name=parts[0], loc=f(parts[1]), dim=f(parts[2]), mat=parts[3], rot=[0, 0, 0], rep=[1, [0, 0, 0]])
    for extra in parts[4:]:
        k, v = extra.split(None, 1)
        if k == "rot": o["rot"] = f(v)
        if k == "repeat": n, *d = f(v); o["rep"] = [int(n), d]
    setrows.append(o)
brief = open(os.path.join(P, cfg.get("brief", "brief.md")), encoding="utf-8").read(); shots = []   # opt-in "brief": a proposed shot list (e.g. brief.folded.md) previewed before Theo approves it
for mm in re.finditer(r"^\|\s*(\d+)\s*\|\s*([\d.]+)-([\d.]+)\s*\|\s*(\w+)\s*\|([^|]*)\|([^|]*)\|([^|]*)\|", brief, re.M):
    n = mm.group(1)
    if any(s["n"] == n for s in shots): continue
    line = mm.group(6).strip(); who = re.match(r"(TAKE|VO)\s+(\w+)", line)
    shots.append(dict(n=n, a=float(mm.group(2)), b=float(mm.group(3)), grp=mm.group(4), pic=mm.group(5).strip(),
                      line=" ".join(re.findall(r'"([^"]+)"', line)).replace("*", ""), cam=mm.group(7).strip(),
                      who=(who.group(2).replace("antagonist_1", "smiley") if who else ("card" if line.startswith("CARD") else ""))))
_insp = os.path.join(P, cfg.get("inserts", os.path.join("edit", "inserts.json")))   # opt-in "inserts": the insert file that goes with a proposed "brief"
ins = json.load(open(_insp)) if os.path.exists(_insp) else {}
DUR = shots[-1]["b"]
NAMES = {"mira": "Mira", "theo": "Theo", "smiley": "Smiley", "case_tan": "tan case", "case_black": "black case", "tablet": "tablet"}

clips = []
for s in shots:
    c = cfg["shots"].get(s["n"]); d = s["b"] - s["a"]
    if c:
        lab = f"S{s['n']} · {s['a']:.1f}-{s['b']:.1f}s · take {s['grp']} · {c['lens']}mm" + (f" · {c['move']}" if c.get("move") else "")
        clips.append(f'<div id="shot{s["n"]}" class="clip shot" data-start="{s["a"]}" data-duration="{d:.2f}" data-track-index="1" data-shot="{s["n"]}" '
                     f'title="{html.escape(s["pic"])}"><span class="lab">{html.escape(lab)}</span></div>')
    else:
        label = (ins.get(s["n"], {}) or {}).get("label", "REAL SCREEN")
        tag = "END CARD" if s["who"] == "card" or "END CARD" in label else "REAL READ"
        body = html.escape(re.sub(r"^(REAL READ|END CARD):\s*", "", label))
        clips.append(f'<div id="shot{s["n"]}" class="clip card" data-start="{s["a"]}" data-duration="{d:.2f}" data-track-index="1" data-shot="{s["n"]}">'
                     f'<span class="lab">S{s["n"]} · {s["a"]:.1f}-{s["b"]:.1f}s · insert</span><span class="ctag">{tag}</span><span class="cbody">{body}</span></div>')
    if s["line"] and s["who"] != "card":
        clips.append(f'<div id="sub{s["n"]}" class="clip sub" data-start="{s["a"]}" data-duration="{d:.2f}" data-track-index="2">'
                     f'<b>{html.escape(s["who"].upper())}</b> {html.escape(s["line"])}</div>')
tags = "".join(f'<div id="tag-{k}" class="tag" data-layout-allow-overlap data-name="{k}">{NAMES.get(k, k)}</div>' for k in list(cfg["actors"]) + [p for p in cfg["props"] if not cfg["props"][p].get("notag")])

OPT_LOOK = "look" in cfg or "lights" in cfg
OPT_FACES = bool(cfg.get("faces"))
OPT_STRIDE = any(a.get("stride") for a in cfg["actors"].values())
OPT_HOLOACT = any(a.get("holo") for a in cfg["actors"].values())
OPT_EAR = any(any(k[1] == "ear" for k in p.get("keys", [])) for p in cfg["props"].values())
OPT_HOLO3D = bool(cfg.get("holo3d"))
HOLO = [dict(n=int(s["n"]), a=s["a"], b=s["b"], **ins[s["n"]]["holo"]) for s in shots if (ins.get(s["n"]) or {}).get("holo")]

page = r"""<!DOCTYPE html>
<html lang="en" data-resolution="portrait"><head><meta charset="UTF-8"><meta name="viewport" content="width=1080, height=1920">
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
<script type="importmap">{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js"}}</script>
<style>
*{margin:0;padding:0;box-sizing:border-box} html,body{width:1080px;height:1920px;overflow:hidden;background:#0b0f14}
#root{position:relative;width:1080px;height:1920px;overflow:hidden;font-family:system-ui,sans-serif;color:#f3efe6}
#gl{position:absolute;inset:0;width:1080px;height:1920px}
.shot{position:absolute;inset:0;pointer-events:auto}
.lab{position:absolute;left:36px;top:36px;font:600 30px ui-monospace,monospace;color:#ffd08a;background:#0009;padding:8px 14px;border-radius:10px}
.card{position:absolute;inset:0;background:radial-gradient(900px 1100px at 90% -10%,rgba(255,170,92,.3),transparent 60%),#0d262c}
.ctag{display:block;position:absolute;left:70px;top:150px;background:#ffb766;color:#141a21;font:800 40px system-ui;padding:12px 22px;border-radius:10px}
.cbody{display:block;position:absolute;left:70px;right:70px;top:260px;font:500 54px/1.25 system-ui;color:#eee}
.sub{position:absolute;left:60px;right:60px;top:1560px;text-align:center;font:600 50px/1.2 system-ui;color:#fff;text-shadow:0 3px 10px #000,0 0 3px #000}
.sub b{color:#ffcf96;font-size:34px;letter-spacing:.12em;display:block;margin-bottom:8px}
.tag{position:absolute;left:0;top:0;transform:translate(-50%,-100%);font:700 26px system-ui;color:#111;background:#ffe9a8e6;padding:4px 12px;border-radius:999px;white-space:nowrap;pointer-events:auto;z-index:4}
.tag.prop{background:#bfe3ffe6}
.tag.off{display:none}
</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="__DUR__" data-fps="24" data-width="1080" data-height="1920">
<canvas id="gl" width="1080" height="1920"></canvas>
__CLIPS__
__TAGS__
</div>
<script>
window.ANIM = __CFG__; window.SET = __SET__; window.SHOTS = __SHOTS__;
const tl = gsap.timeline({paused:true}); window.__clock = {t:0};
tl.to(window.__clock, {t:__DUR__, duration:__DUR__, ease:"none", onUpdate(){ window.__draw && window.__draw(window.__clock.t); }}, 0);
window.__timelines = window.__timelines || {}; window.__timelines["main"] = tl; tl.seek(0);
</script>
<script type="module">
import * as THREE from "three";
const C = window.ANIM, W = 1080, H = 1920, D2R = Math.PI/180;
const renderer = new THREE.WebGLRenderer({canvas: document.getElementById("gl"), antialias: true, preserveDrawingBuffer: true});
renderer.setPixelRatio(1); renderer.setSize(W, H, false);
const scene = new THREE.Scene(); scene.background = new THREE.Color(0x1a1f27); scene.fog = new THREE.FogExp2(0x2c323b, 0.035);
scene.add(new THREE.HemisphereLight(0xb8c8dc, 0x3a3024, 2.2));
const PAL = {wood:0x3a2a1e, steel:0x2c3036, stone:0x5a5650, white:0xe6e6df, lamp:0xfff2d0, clockface:0xf4ecd0, water:0x080a0d, dark:0x111111,
             paint:0x56604f, glass:0x9fb4c0, frosted:0xd8dde0, chrome:0xc8c8cc};
const SEE = {glass: .16, frosted: .55};   // see-through materials (one-way glass, frosted door window): opacity
const M = {}; const mat = (k, c, e) => M[k] || (M[k] = new THREE.MeshStandardMaterial({color: c, roughness: k === "glass" ? .1 : .7, emissive: e ? c : 0x000000, emissiveIntensity: e || 0,
  transparent: k in SEE, opacity: SEE[k] ?? 1, depthWrite: !(k in SEE)}));
const HIDE = new Set(C.set_override || []);   // set rows replaced by an animated prop (e.g. a door that opens)
const geo = {box: new THREE.BoxGeometry(1,1,1)};
function mesh(kind, dim, m) {
  let g;
  if (kind === "BOX") g = geo.box;
  else if (kind === "CYL") { g = new THREE.CylinderGeometry(dim[0], dim[0], dim[1], 16); g.rotateX(Math.PI/2); }
  else g = new THREE.SphereGeometry(dim[0], 16, 10);
  const o = new THREE.Mesh(g, m); if (kind === "BOX") o.scale.set(dim[0], dim[1], dim[2]); o.rotation.order = "ZYX"; return o;
}
for (const r of window.SET) {
  if (HIDE.has(r.name)) continue;
  const [n, d] = r.rep;
  for (let i = 0; i < n; i++) {
    const o = mesh(r.k, r.dim, mat(r.mat, PAL[r.mat] ?? 0x888888, r.mat === "lamp" ? 2.5 : (r.mat === "clockface" ? .8 : 0)));
    o.position.set(r.loc[0] + i*d[0], r.loc[1] + i*d[1], r.loc[2] + i*d[2]); o.rotation.set(r.rot[0]*D2R, r.rot[1]*D2R, r.rot[2]*D2R); scene.add(o);
    if (r.mat === "lamp") { const L = new THREE.PointLight(0xff9a4a, 6, 9, 1.6); L.position.copy(o.position); scene.add(L); }
  }
}
const grp = (parent, x=0, y=0, z=0) => { const g = new THREE.Group(); g.rotation.order = "ZYX"; g.position.set(x, y, z); parent.add(g); return g; };
const put = (parent, kind, dim, m, x, y, z) => { const o = mesh(kind, dim, m); o.position.set(x, y, z); parent.add(o); return o; };
const ease = u => u*u*(3 - 2*u);
function sample(keys, t, n) {        // keys: [t, v1..vn] -> eased values at t
  if (t <= keys[0][0]) return keys[0].slice(1);
  for (let i = 0; i < keys.length - 1; i++) { const a = keys[i], b = keys[i+1];
    if (t <= b[0]) { const u = ease((t - a[0]) / Math.max(1e-6, b[0] - a[0])); return a.slice(1).map((v, j) => v + (b[j+1] - v) * u); } }
  return keys[keys.length - 1].slice(1);
}
// ---- 'pose' figure (seated | stand): same maths as tools/blockcheck.py actor_body(); hands are WORLD targets solved by 2-bone IK
const A3 = (a, b) => [a[0]+b[0], a[1]+b[1], a[2]+b[2]], S3 = (a, b) => [a[0]-b[0], a[1]-b[1], a[2]-b[2]], M3 = (a, k) => [a[0]*k, a[1]*k, a[2]*k];
const D3 = (a, b) => a[0]*b[0] + a[1]*b[1] + a[2]*b[2], N3 = a => Math.sqrt(D3(a, a)), U3 = a => M3(a, 1/(N3(a) || 1e-9));
function body(a, t) {
  const [x, y, z, yaw, bend] = sample(a.keys, t), H = a.height, Y = yaw*D2R, B = bend*D2R;
  const fwd = [Math.cos(Y), Math.sin(Y), 0], left = [-Math.sin(Y), Math.cos(Y), 0], seated = a.pose === "seated", smiley = a.look === "smiley";
  const hip = [x, y, z + (seated ? (a.seat ?? .46) + .06 : .53*H)], spine = [fwd[0]*Math.sin(B), fwd[1]*Math.sin(B), Math.cos(B)];
  const Lt = .30*H, neck = A3(hip, M3(spine, Lt)), hr = smiley ? .16 : .065*H, head = A3(hip, M3(spine, Lt + .04*H + hr));
  const w = .115*H, Lu = .186*H, Lf = .146*H + .04, o = {hip, neck, head, hr, spine, fwd, left, yaw, segs: {}};
  for (const [side, s] of [["L", 1], ["R", -1]]) {
    const sh = A3(A3(neck, M3(left, w*s)), M3(spine, -.02)), hk = a.hands && a.hands[side];
    let T = hk ? sample(hk, t).slice(0, 3) : seated ? A3(A3(hip, M3(fwd, .22*H)), A3(M3(left, .1*H*s), [0, 0, .1])) : A3(A3(sh, [0, 0, -(Lu + Lf)*.96]), M3(left, .03*s));
    let d = S3(T, sh), dl = N3(d); const reach = Lu + Lf;
    if (dl > reach - 1e-3) { T = A3(sh, M3(U3(d), reach - 1e-3)); d = S3(T, sh); dl = N3(d); }
    const u = U3(d); let pole = A3(A3([0, 0, -1], M3(left, .5*s)), M3(fwd, -.3)); pole = U3(S3(pole, M3(u, D3(pole, u))));
    const aa = (Lu*Lu - Lf*Lf + dl*dl)/(2*dl), hh = Math.sqrt(Math.max(0, Lu*Lu - aa*aa)), el = A3(A3(sh, M3(u, aa)), M3(pole, hh));
    o["hand" + side] = T; o.segs["upper" + side] = [sh, el]; o.segs["fore" + side] = [el, T];
    const hj = A3(hip, M3(left, .055*H*s));
    const kn = seated ? A3(A3(hj, M3(fwd, .245*H)), [0, 0, .02]) : A3(hj, [0, 0, -hip[2]/2 + z/2]);
    const ft = seated ? [kn[0] + fwd[0]*.03, kn[1] + fwd[1]*.03, z + .04] : [hj[0], hj[1], z + .04];
    o.segs["thigh" + side] = [hj, kn]; o.segs["shin" + side] = [kn, ft];
  }
  return o;
}
const UC = new THREE.CylinderGeometry(1, 1, 1, 14); UC.rotateX(Math.PI/2); const ZA = new THREE.Vector3(0, 0, 1);
function setSeg(o, a, b, rx, ry, fwd) {          // a unit cylinder (axis Z) stretched from a to b; rx along fwd, ry across
  const P = new THREE.Vector3(...a), Q = new THREE.Vector3(...b), d = Q.clone().sub(P), L = d.length() || 1e-6; d.divideScalar(L);
  o.position.copy(P).add(Q).multiplyScalar(.5);
  if (fwd) { const X = new THREE.Vector3(...fwd); X.addScaledVector(d, -X.dot(d)).normalize(); const Yv = d.clone().cross(X);
    o.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(X, Yv, d)); }
  else o.quaternion.setFromUnitVectors(ZA, d);
  o.scale.set(rx, ry ?? rx, L);
}
const A = {};
for (const [name, a] of Object.entries(C.actors)) {
  const h = a.height / 1.75, col = c => new THREE.Color(c[0], c[1], c[2]);
  const mt = new THREE.MeshStandardMaterial({color: col(a.torso), roughness:.8}), ml = new THREE.MeshStandardMaterial({color: col(a.legs), roughness:.8});
  const mh = new THREE.MeshStandardMaterial({color: col(a.head), roughness:.5, emissive: a.look === "smiley" ? col(a.head) : 0x000000, emissiveIntensity: a.look === "smiley" ? .25 : 0});
  if (a.pose) {
    const ms = new THREE.MeshStandardMaterial({color: col(a.skin || (a.look === "smiley" ? [.86, .66, .52] : a.head)), roughness: .6});
    const ink = new THREE.MeshStandardMaterial({color: 0x050505}), seg = {}, P = {};
    const man = a.look !== "woman", rT = a.girth ?? (man ? .17 : .15);
    for (const k of ["upperL", "upperR", "foreL", "foreR"]) seg[k] = new THREE.Mesh(UC, mt);
    for (const k of ["thighL", "thighR", "shinL", "shinR"]) seg[k] = new THREE.Mesh(UC, ml);
    seg.torso = new THREE.Mesh(UC, mt); Object.values(seg).forEach(o => scene.add(o));
    const hd = grp(scene); put(hd, "BALL", [a.look === "smiley" ? .16 : .065*a.height], mh, 0, 0, 0);
    if (a.look === "smiley") { for (const s of [1, -1]) put(hd, "BALL", [.026], ink, .15, .055*s, .04); put(hd, "BOX", [.02, .13, .02], ink, .155, 0, -.04); }
    else { put(hd, "BALL", [.068*a.height], new THREE.MeshStandardMaterial({color: col(a.hair || [.05, .04, .03])}), -.03, 0, .025);
           for (const s of [1, -1]) put(hd, "BALL", [.012], ink, .063*a.height, .033*s, .005); }
    const hands = {L: put(scene, "BALL", [.042], ms, 0, 0, 0), R: put(scene, "BALL", [.042], ms, 0, 0, 0)};
    const tie = a.look === "smiley" ? put(scene, "BOX", [.05, .12, .05], new THREE.MeshStandardMaterial({color: 0xb00808}), 0, 0, 0) : null;
    A[name] = {a, h, pose: true, seg, hd, hands, tie, rT, man, top: new THREE.Object3D()}; scene.add(A[name].top);
    continue;
  }
  const root = grp(scene), hip = grp(root, 0, 0, .92*h);
  for (const s of [1, -1]) put(root, "CYL", [.07, .92*h], ml, 0, .1*s, .46*h);
  put(hip, "CYL", [a.look === "woman" ? .15 : .17, .62*h], mt, 0, 0, .3*h);
  const head = grp(hip, 0, 0, .66*h); put(head, "BALL", [a.look === "smiley" ? .16 : .11], mh, 0, 0, .13*h);
  const ink = new THREE.MeshStandardMaterial({color: 0x050505});
  if (a.look === "smiley") {
    for (const s of [1, -1]) put(head, "BALL", [.026], ink, .15, .055*s, .17*h);
    put(head, "BOX", [.02, .13, .02], ink, .155, 0, .09*h); put(hip, "BOX", [.02, .12, .05], new THREE.MeshStandardMaterial({color: 0xb00808}), .17, 0, .6*h);
  } else {
    put(head, "BALL", [.1], new THREE.MeshStandardMaterial({color: col(a.hair)}), -.045, 0, .17*h);
    for (const s of [1, -1]) put(head, "BALL", [.014], ink, .1, .035*s, .14*h);
  }
  const arms = {};
  for (const [side, s] of [["L", 1], ["R", -1]]) { arms[side] = grp(hip, 0, .21*s, .58*h); put(arms[side], "CYL", [.05, .6*h], mt, 0, 0, -.3*h); }
  A[name] = {a, h, root, hip, head, arms, top: grp(head, 0, 0, .3*h)};
}
function actorAt(name, t) { return sample(C.actors[name].keys, t); }   // [x, y, z, yaw, bend]
function handPos(name, hand, t) {
  if (A[name].pose && hand !== "chest") { const b = body(C.actors[name], t); return [...b["hand" + hand.slice(-1)], b.yaw]; }
  const [x, y, z, yaw] = actorAt(name, t), h = A[name].h, c = Math.cos(yaw*D2R), s = Math.sin(yaw*D2R);
  const [lx, ly, lz] = {R: [.12, -.27, .45*h], L: [.12, .27, .45*h], chest: [.32, .12, 1.22*h]}[hand];
  return [x + lx*c - ly*s, y + lx*s + ly*c, z + lz, yaw];
}
const PR = {};
for (const [name, p] of Object.entries(C.props)) {
  const m = new THREE.MeshStandardMaterial({color: new THREE.Color(...p.color), roughness: .6, emissive: p.glow ? new THREE.Color(...p.color) : 0x000000, emissiveIntensity: p.glow ? 1.2 : 0,
    transparent: p.opacity != null, opacity: p.opacity ?? 1, depthWrite: p.opacity == null});
  const o = mesh("BOX", p.size, m); scene.add(o); PR[name] = {p, o};
  if (p.lid) {   // optional: flat_size [w,d,h] (default the Bridge case .5 x .4 x .12), flat_z (base height), hinge "S" (lid opens on the south side), inner "page"
    const k = p.keys[p.keys.length - 2], fs = p.flat_size || [.5, .4, .12], flat = grp(scene, k[1][0], k[1][1], p.flat_z ?? 0); PR[name].flat = flat; PR[name].tflat = k[0];
    if (p.hinge === "S") flat.rotation.z = Math.PI;
    put(flat, "BOX", fs, m, 0, 0, fs[2]/2);
    const chrome = new THREE.MeshStandardMaterial({color: 0xd0d0d4, metalness: .8, roughness: .3});
    for (const s of [1, -1]) put(flat, "BOX", [.05, .015, .04], chrome, fs[0]*.26*s, -(fs[1]/2 + .005), fs[2] - .02);
    if (p.inner === "page") put(flat, "BOX", [.21, .297, .003], new THREE.MeshStandardMaterial({color: 0xf4f4ee, emissive: 0xf4f4ee, emissiveIntensity: .15}), 0, 0, fs[2] + .002);
    else {
      put(flat, "BOX", [fs[0] - .04, fs[1] - .04, .002], new THREE.MeshStandardMaterial({color: 0x5a5a5c}), 0, 0, fs[2] + .001);
      const hole = new THREE.MeshStandardMaterial({color: 0x020202});
      for (let i = 0; i < 12; i++) if (i % 2 === Math.floor(i/6) % 2) put(flat, "BOX", [.05, .11, .002], hole, -.17 + (i%6)*.068, -.08 + Math.floor(i/6)*.16, fs[2] + .003);
    }
    const hinge = grp(flat, 0, fs[1]/2, fs[2]); put(hinge, "BOX", [fs[0], fs[1], .04], m, 0, -fs[1]/2, .02); PR[name].hinge = hinge;
  }
}
function placeProp(name, t) {
  const {p, o} = PR[name];
  if (name === "tablet") { const [x, y, z, yaw] = handPos(p.follow, "chest", t); o.position.set(x, y, z); o.rotation.set(0, -25*D2R, (yaw + 90)*D2R); return; }
  const ks = p.keys; let i = 0; while (i < ks.length - 2 && t > ks[i+1][0]) i++;
  const [t0, v0] = ks[i], [t1, v1] = ks[Math.min(i+1, ks.length-1)];
  const val = (v, tt) => v === "hand" ? (() => { const [x, y, z, yaw] = handPos(p.follow, p.hand, tt); return [x, y, z, 0, 0, yaw]; })() : v;
  const u = t <= t0 ? 0 : t >= t1 ? 1 : ease((t - t0) / Math.max(1e-6, t1 - t0));
  const a = val(v0, t), b = val(v1, t), q = a.map((x, j) => x + (b[j] - x)*u);
  o.position.set(q[0], q[1], q[2]); o.rotation.set(q[3]*D2R, q[4]*D2R, q[5]*D2R);
  if (p.swing && t >= p.swing[0] && t <= p.swing[1]) o.rotation.y = p.swing[2]*D2R*Math.sin((t - p.swing[0]) * Math.PI / .45);
  if (PR[name].flat) {
    const on = t >= PR[name].tflat; o.visible = !on; PR[name].flat.visible = on;
    const [lo, l1, ang] = p.lid_open; PR[name].hinge.rotation.x = -ang*D2R*(t <= lo ? 0 : t >= l1 ? 1 : ease((t - lo)/(l1 - lo)));
  }
}
const cam = new THREE.PerspectiveCamera(40, W/H, .05, 400); cam.up.set(0, 0, 1);
const tagEls = {}; document.querySelectorAll(".tag").forEach(e => { tagEls[e.dataset.name] = e; if (C.props[e.dataset.name]) e.classList.add("prop"); });
const V = new THREE.Vector3();
const CH = (C.chains || []).map(c => { const o = new THREE.Mesh(UC, new THREE.MeshStandardMaterial({color: 0xc8c8cc, metalness: .8, roughness: .3})); scene.add(o); return {c, o}; });
function draw(t) {
  for (const [name, X] of Object.entries(A)) {
    if (X.pose) {
      const b = body(X.a, t), s = X.seg, ra = X.man ? .05 : .045;
      setSeg(s.torso, b.hip, A3(b.neck, M3(b.spine, .03)), X.rT*.75, X.rT*1.1, b.fwd);
      for (const k of ["L", "R"]) { setSeg(s["upper" + k], ...b.segs["upper" + k], ra); setSeg(s["fore" + k], ...b.segs["fore" + k], .038);
        setSeg(s["thigh" + k], ...b.segs["thigh" + k], .07); setSeg(s["shin" + k], ...b.segs["shin" + k], .05); X.hands[k].position.set(...b["hand" + k]); }
      const hk = X.a.parts && X.a.parts.head ? sample(X.a.parts.head, t) : [0, 0, 0];
      X.hd.position.set(...b.head); X.hd.rotation.set(0, (hk[1] || 0)*D2R, (b.yaw + (hk[0] || 0))*D2R);
      if (X.tie) { X.tie.position.set(...A3(A3(b.neck, M3(b.fwd, X.rT*.8)), [0, 0, -.06])); X.tie.rotation.set(0, 0, b.yaw*D2R); }
      X.top.position.set(b.head[0], b.head[1], b.head[2] + b.hr + .12);
      continue;
    }
    const [x, y, z, yaw, bend] = actorAt(name, t); X.root.position.set(x, y, z); X.root.rotation.set(0, 0, yaw*D2R); X.hip.rotation.set(0, bend*D2R, 0);
    for (const [part, keys] of Object.entries(X.a.parts || {})) {
      const [p, b, c] = sample(keys, t);
      if (part === "head") X.head.rotation.set(0, b*D2R, 0);
      else { const s = part.endsWith("L") ? 1 : -1; X.arms[part.slice(-1)].rotation.set(-c*D2R*s, p*D2R, 0); }
    }
  }
  for (const name of Object.keys(PR)) placeProp(name, t);
  for (const {c, o} of CH) {   // chains: [actor, "L"|"R", prop, [local handle offset]] (a cuff chain)
    const h = handPos(c[0], c[1], t), P = PR[c[2]].o, off = new THREE.Vector3(...(c[3] || [0, 0, 0])).applyEuler(P.rotation).add(P.position);
    setSeg(o, [h[0], h[1], h[2]], [off.x, off.y, off.z], .006); o.visible = P.visible;
  }
  const sh = window.SHOTS.find(s => t >= s.a && t < s.b) || window.SHOTS[window.SHOTS.length - 1], c = C.shots[sh.n];
  const live = !!c;
  if (live) {
    const u = ease(Math.min(1, Math.max(0, (t - sh.a) / (sh.b - sh.a))));
    const L = (a, b) => a.map((v, j) => v + (b[j] - v)*u), q = L(c.t0, c.t1);
    let p = L(c.p0, c.p1);
    if (c.orbit) { const o = c.orbit, a = (o.a0 + (o.a1 - o.a0)*u) * D2R;   // true arc: bearing a0 -> a1 (deg, 0 = EAST, CCW) around o.c at radius o.r
      p = [o.c[0] + o.r*Math.cos(a), o.c[1] + o.r*Math.sin(a), p[2]]; }
    if (c.shake) { const k = c.shake;                                    // handheld: deterministic jitter from the clock (no RNG, frame-exact)
      p = [p[0] + k*(Math.sin(t*7.1) + .5*Math.sin(t*13.7)), p[1] + k*(Math.sin(t*6.3 + 1) + .5*Math.sin(t*15.1)), p[2] + k*(Math.sin(t*8.9 + 2) + .5*Math.sin(t*11.3))]; }
    cam.position.set(...p); cam.lookAt(q[0], q[1], q[2]);
    cam.fov = 2*Math.atan(18 / c.lens) / D2R; cam.updateProjectionMatrix();
    renderer.render(scene, cam);
  }
  for (const [name, el] of Object.entries(tagEls)) {
    const obj = A[name] ? A[name].top : (PR[name].flat && PR[name].flat.visible ? PR[name].flat : PR[name].o);
    obj.getWorldPosition(V); V.project(cam);
    const vis = live && V.z < 1 && Math.abs(V.x) < .95 && (1 - V.y)/2*H > 140 && (1 - V.y)/2*H < 1480;   // keep tags off the label and subtitle bands
    el.classList.toggle("off", !vis);
    if (vis) { el.style.left = ((V.x + 1)/2*W).toFixed(0) + "px"; el.style.top = ((1 - V.y)/2*H - 10).toFixed(0) + "px"; }
  }
}
window.__draw = draw; draw(window.__clock.t);   // drawn ONLY from the GSAP clock (onUpdate): wall-clock loops break frame capture (hyperframes check)
</script></body></html>"""
def inject(anchor, new):
    global page
    assert page.count(anchor) == 1, anchor[:60]
    page = page.replace(anchor, new)
if cfg.get("set_hide"):   # opt-in (2026-12-08 vref-B): "set_hide": {"name#i": [t0, t1]} hides instance i of a (repeated) set row from t0 to t1 only
    inject("o.rotation.set(r.rot[0]*D2R, r.rot[1]*D2R, r.rot[2]*D2R); scene.add(o);", "o.rotation.set(r.rot[0]*D2R, r.rot[1]*D2R, r.rot[2]*D2R); scene.add(o); SHX(r.name + \"#\" + i, o);")
    inject("for (const r of window.SET) {", "const SHL = []; const SHX = (k, o) => { const w = (C.set_hide || {})[k]; if (w) SHL.push([o, w]); };\nfor (const r of window.SET) {")
    inject("  const sh = window.SHOTS.find(s => t >= s.a", "  for (const [o, w] of SHL) o.visible = !(t >= w[0] && t < w[1]);\n  const sh = window.SHOTS.find(s => t >= s.a")
if OPT_LOOK:
    inject("scene.add(new THREE.HemisphereLight(0xb8c8dc, 0x3a3024, 2.2));", r'''const LK = C.look || {}; if (LK.bg != null) scene.background = new THREE.Color(LK.bg); if (LK.fog != null) scene.fog = new THREE.FogExp2(LK.fog, LK.fogd ?? .035);
scene.add(new THREE.HemisphereLight(LK.sky ?? 0xb8c8dc, LK.ground ?? 0x3a3024, LK.amb ?? 2.2));''')
    inject("const SEE = {glass: .16, frosted: .55};", r'''for (const [k, v] of Object.entries(LK.pal || {})) PAL[k] = new THREE.Color(v).getHex();
const SEE = {glass: .16, frosted: .55};''')
    inject("const grp = (parent, x=0, y=0, z=0) =>", r'''for (const L of (C.lights || [])) { const pl = new THREE.PointLight(new THREE.Color(L[3]), L[4], L[5] || 12, 1.6); pl.position.set(L[0], L[1], L[2]); scene.add(pl); }
for (const S of (LK.strips || [])) { const m = new THREE.MeshStandardMaterial({color: new THREE.Color(S[4]), emissive: new THREE.Color(S[4]), emissiveIntensity: S[5] ?? 1.5});
  const o = new THREE.Mesh(geo.box, m); o.scale.set(S[1] - S[0], .07, .07); o.position.set((S[0] + S[1])/2, S[2], S[3]); scene.add(o); }
const grp = (parent, x=0, y=0, z=0) =>''')
if (cfg.get("look") or {}).get("faceless") and not OPT_FACES:   # opt-in (2026-12-09, kit3d): house rule "no modelled faces": drop the default two eye dots on non-smiley heads
    inject('''           for (const s of [1, -1]) put(hd, "BALL", [.012], ink, .063*a.height, .033*s, .005); }''', '''           }''')
if OPT_FACES:
    inject('''           for (const s of [1, -1]) put(hd, "BALL", [.012], ink, .063*a.height, .033*s, .005); }''', r'''           { const r = .065*a.height, e = r*.22, fc = {eyes: [], pup: [], r};
             const wh = new THREE.MeshStandardMaterial({color: 0xf4f4ee, roughness: .4}), br = new THREE.MeshStandardMaterial({color: col(a.hair || [.05, .04, .03])}), lip = new THREE.MeshStandardMaterial({color: 0x4a0c0c});
             for (const s of [1, -1]) { fc.eyes.push(put(hd, "BALL", [e], wh, r*.80, r*.36*s, r*.14)); fc.pup.push(put(hd, "BALL", [e*.55], ink, r*.80 + e*.78, r*.36*s, r*.14));
               put(hd, "BOX", [r*.05, r*.36, r*.07], br, r*.80, r*.37*s, r*.40); }
             put(hd, "BOX", [r*.16, r*.10, r*.18], mh, r*.98, 0, -r*.06);
             fc.mouth = put(hd, "BOX", [r*.05, r*.44, r*.06], lip, r*.88, 0, -r*.46); fc.mouthZ = r*.06; fc.mouthPos = -r*.46; hd.userData.face = fc; } }''')
    inject("function draw(t) {", r'''const wrap = d => ((d + 540) % 360) - 180;
function gazePt(keys, t) { let k = null; for (const g of keys) if (t >= g[0]) k = g[1]; if (k == null) k = keys[0][1];
  if (Array.isArray(k)) return k; if (C.actors[k]) return body(C.actors[k], t).head; if (PR[k]) return PR[k].o.position.toArray();
  const H3 = window.__h3 && window.__h3[k]; return H3 ? H3.getWorldPosition(new THREE.Vector3()).toArray() : null; }
function draw(t) {
  const SHT = window.SHOTS.find(s => t >= s.a && t < s.b) || window.SHOTS[window.SHOTS.length - 1], SPK = SHT.who || "";''')
    inject("X.hd.position.set(...b.head); X.hd.rotation.set(0, (hk[1] || 0)*D2R, (b.yaw + (hk[0] || 0))*D2R);", r'''X.hd.position.set(...b.head);
      let hy = hk[0] || 0, hp = hk[1] || 0; const fc = X.hd.userData.face;
      if (fc) {   // faces: talk (mouth, nod), blink, and the head turns toward the partner or the smiley
        const talk = SPK === name, others = Object.keys(A).filter(k => k !== name && A[k].pose && C.actors[k].look !== "smiley");
        const tgtName = talk ? others[0] : (SPK && A[SPK] && others.includes(SPK) ? SPK : (C.actors.smiley ? "smiley" : others[0]));
        if (tgtName && !X.a.gaze) { const tb = body(C.actors[tgtName], t).head, brg = Math.atan2(tb[1] - b.head[1], tb[0] - b.head[0]) / D2R;
          hy += Math.max(-(C.faces_turn || 50), Math.min((C.faces_turn || 50), wrap(brg - b.yaw))) * .85; }
        const open = talk ? Math.abs(Math.sin(t*13.0)) * (.55 + .45*Math.abs(Math.sin(t*4.1))) : 0;
        fc.mouth.scale.z = fc.mouthZ * (1 + open*5); fc.mouth.position.z = fc.mouthPos - open*fc.r*.10;
        const bl = (t % 4.3) < .11 ? .12 : 1; for (const e of fc.eyes.concat(fc.pup)) e.scale.z = bl;
        if (talk) hp += 3.5*Math.sin(t*6.2);
      }
      if (X.a.gaze) { const tg = gazePt(X.a.gaze, t);   // gaze: an explicit look target (yaw + pitch), clamped to faces_turn
        if (tg) { const dx = tg[0] - b.head[0], dy = tg[1] - b.head[1], lim = C.faces_turn || 50;
          hy += Math.max(-lim, Math.min(lim, wrap(Math.atan2(dy, dx)/D2R - b.yaw))); hp += Math.max(-35, Math.min(35, -Math.atan2(tg[2] - b.head[2], Math.hypot(dx, dy))/D2R)); } }
      X.hd.rotation.set(0, hp*D2R, (b.yaw + hy)*D2R);''')
if OPT_STRIDE:
    inject("""    const kn = seated ? A3(A3(hj, M3(fwd, .245*H)), [0, 0, .02]) : A3(hj, [0, 0, -hip[2]/2 + z/2]);
    const ft = seated ? [kn[0] + fwd[0]*.03, kn[1] + fwd[1]*.03, z + .04] : [hj[0], hj[1], z + .04];""", r"""    let kn = seated ? A3(A3(hj, M3(fwd, .245*H)), [0, 0, .02]) : A3(hj, [0, 0, -hip[2]/2 + z/2]);
    let ft = seated ? [kn[0] + fwd[0]*.03, kn[1] + fwd[1]*.03, z + .04] : [hj[0], hj[1], z + .04];
    if (a.stride && !seated) { const p0 = sample(a.keys, t - .05), p1 = sample(a.keys, t + .05), sp = Math.hypot(p1[0] - p0[0], p1[1] - p0[1]) / .1;
      const m = Math.min(1, sp / .6), ph = Math.sin(t * 2 * Math.PI * .95) * s, sw = .26 * H / 1.75 * m * ph;
      ft = [hj[0] + fwd[0]*sw, hj[1] + fwd[1]*sw, z + .04 + .05 * m * Math.max(0, -ph)];
      kn = [(hj[0] + ft[0])/2 + fwd[0]*.05*m, (hj[1] + ft[1])/2 + fwd[1]*.05*m, (hj[2] + ft[2])/2]; }""")
if OPT_HOLOACT:
    inject("""    const hands = {L: put(scene, "BALL", [.042], ms, 0, 0, 0), R: put(scene, "BALL", [.042], ms, 0, 0, 0)};""", r"""    if (a.holo) { for (const m of [mt, ml, ms]) { m.color.set(a.holo); m.emissive.set(a.holo); m.emissiveIntensity = .9; m.transparent = true; m.opacity = .42; m.depthWrite = false; }
      mh.transparent = true; mh.opacity = .88; mh.emissiveIntensity = .7; }
    const hands = {L: put(scene, "BALL", [.042], ms, 0, 0, 0), R: put(scene, "BALL", [.042], ms, 0, 0, 0)};""")
    inject("""    const tie = a.look === "smiley" ? put(scene, "BOX", [.05, .12, .05], new THREE.MeshStandardMaterial({color: 0xb00808}), 0, 0, 0) : null;""", r"""    const tie = a.look === "smiley" ? put(scene, "BOX", [.05, .12, .05], new THREE.MeshStandardMaterial({color: 0xb00808}), 0, 0, 0) : null;
    if (a.holo && tie) { tie.material.emissive.set(0xff2020); tie.material.emissiveIntensity = .8; tie.material.transparent = true; tie.material.opacity = .7; }""")
if OPT_EAR:
    inject("""  const val = (v, tt) => v === "hand" ?""", r"""  const val = (v, tt) => v === "ear" ? (() => { const b = body(C.actors[p.follow], tt), hr = b.hr; return [...A3(A3(b.head, M3(b.left, hr*.95)), [0, 0, -hr*.1]), 0, 0, b.yaw]; })() : v === "hand" ?""")
if OPT_HOLO3D:
    inject("""function draw(t) {""", r"""// ---- holo3d: translucent hologram objects (additive light; canvas shapes, no words)
const H3 = window.__h3 = {}, H3L = [];
function holoTex(kind, col) {
  const cv = document.createElement("canvas"); cv.width = 512; cv.height = 512; const g = cv.getContext("2d"), c = col || "#5ff0ff";
  g.strokeStyle = c; g.fillStyle = c; g.lineWidth = 10; g.globalAlpha = 1;
  const frame = () => { g.globalAlpha = .18; g.fillRect(0, 0, 512, 512); g.globalAlpha = 1; g.strokeRect(8, 8, 496, 496); };
  const smi = (x, y, r) => { g.save(); g.fillStyle = "#ffd21f"; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); g.fillStyle = "#222"; g.beginPath(); g.arc(x - r*.35, y - r*.2, r*.12, 0, 7); g.arc(x + r*.35, y - r*.2, r*.12, 0, 7); g.fill();
    g.strokeStyle = "#222"; g.lineWidth = r*.12; g.beginPath(); g.arc(x, y + r*.05, r*.55, .5, Math.PI - .5); g.stroke(); g.restore(); };
  const bars = (x, y, w, h, vals) => vals.forEach((v, i) => g.fillRect(x + i * w / vals.length + 4, y + h - v * h, w / vals.length - 8, v * h));
  if (kind === "banner") { frame(); smi(120, 170, 70); g.fillStyle = "#ff3048"; g.fillRect(220, 100, 260, 140); g.strokeStyle = "#ffe14a"; g.strokeRect(220, 100, 260, 140); g.fillStyle = c; bars(40, 300, 430, 170, [.15, .3, .55, .9, .95, .96]); }
  else if (kind === "shop") { frame(); g.strokeRect(70, 120, 372, 330); g.beginPath(); g.moveTo(60, 120); g.lineTo(256, 40); g.lineTo(452, 120); g.stroke(); for (let i = 0; i < 3; i++) g.strokeRect(100 + i * 110, 220, 80, 230); smi(256, 170, 34); }
  else if (kind === "coins") { frame(); g.strokeRect(170, 180, 170, 270); for (let i = 0; i < 12; i++) { g.fillStyle = "#ffd21f"; g.beginPath(); g.arc(200 + (i % 4) * 36, 430 - Math.floor(i / 4) * 36, 15, 0, 7); g.fill(); } g.fillStyle = c; bars(370, 120, 110, 330, [.2, .45, .7, .95]); }
  else if (kind === "pile") { g.globalAlpha = .9; for (let i = 0; i < 9; i++) { g.save(); g.translate(256, 470 - i * 46); g.rotate(((i * 37) % 17 - 8) * .03); g.globalAlpha = .25; g.fillRect(-150, -26, 300, 52); g.globalAlpha = 1; g.lineWidth = 5; g.strokeRect(-150, -26, 300, 52); g.restore(); } }
  else if (kind === "rival") { frame(); g.strokeStyle = "#ffd21f"; g.strokeRect(50, 200, 180, 260); g.strokeStyle = "#7dffb0"; g.strokeRect(282, 110, 180, 260); g.fillStyle = "#7dffb0"; g.beginPath(); g.moveTo(372, 60); g.lineTo(412, 100); g.lineTo(332, 100); g.fill(); }
  else if (kind === "engine") { frame(); g.globalAlpha = .9; for (let i = 0; i < 24; i++) g.strokeRect(36 + (i % 6) * 74, 36 + Math.floor(i / 6) * 60, 62, 48); g.globalAlpha = 1;
    for (const [x, cc] of [[110, "#7dffb0"], [256, "#ffd21f"], [402, "#5ff0ff"]]) { g.fillStyle = cc; for (let k = 0; k < 6; k++) { g.beginPath(); g.arc(x, 470 - k * 34, 9, 0, 7); g.fill(); } } }
  else if (kind === "dial") { g.globalAlpha = .22; g.beginPath(); g.arc(256, 256, 236, 0, 7); g.fill(); g.globalAlpha = 1; g.lineWidth = 14; g.beginPath(); g.arc(256, 256, 236, 0, 7); g.stroke();
    for (let i = 0; i <= 20; i++) { const a = (-210 + i * 12) * Math.PI / 180, r0 = i % 5 ? 196 : 170; g.lineWidth = i % 5 ? 6 : 12; g.beginPath(); g.moveTo(256 + r0 * Math.cos(a), 256 + r0 * Math.sin(a)); g.lineTo(256 + 222 * Math.cos(a), 256 + 222 * Math.sin(a)); g.stroke(); }
    g.fillStyle = "#ffd21f"; g.beginPath(); g.arc(256, 256, 40, 0, 7); g.fill(); }
  else if (kind === "needle") { g.fillStyle = "#ffd21f"; g.beginPath(); g.moveTo(256, 60); g.lineTo(276, 256); g.lineTo(236, 256); g.fill(); }
  else if (kind === "ads") { frame(); for (let i = 0; i < 6; i++) { const w = [440, 380, 300, 220, 150, 90][i]; g.globalAlpha = .35; g.fillRect(36, 40 + i * 76, w, 54); g.globalAlpha = 1; g.lineWidth = 5; g.strokeRect(36, 40 + i * 76, w, 54); } }
  else if (kind === "cal") { frame(); g.lineWidth = 4; for (let i = 0; i < 28; i++) { const x = 40 + (i % 7) * 62, y = 110 + Math.floor(i / 7) * 92; g.strokeRect(x, y, 52, 78); if ([4, 11, 19, 24].includes(i)) { g.globalAlpha = .9; g.fillRect(x + 6, y + 6, 40, 66); g.globalAlpha = 1; } } g.fillRect(40, 40, 432, 40); }
  else if (kind === "traffic") { frame(); g.lineWidth = 12; g.beginPath(); [[30, 430], [110, 390], [180, 410], [250, 300], [320, 330], [390, 170], [480, 90]].forEach(([x, y], i) => i ? g.lineTo(x, y) : g.moveTo(x, y)); g.stroke(); g.globalAlpha = .25; g.lineTo(480, 480); g.lineTo(30, 480); g.fill(); }
  else if (kind === "banner0") { frame(); smi(130, 150, 80); g.fillStyle = "#ff3048"; g.fillRect(240, 80, 240, 130); g.strokeStyle = "#ffe14a"; g.strokeRect(240, 80, 240, 130); g.strokeStyle = c; g.lineWidth = 4; g.strokeRect(40, 290, 432, 190); }
  else if (kind === "bar") { g.globalAlpha = .9; g.fillRect(0, 0, 512, 512); }
  else if (kind === "jar") { g.lineWidth = 12; g.beginPath(); g.moveTo(150, 60); g.lineTo(150, 110); g.quadraticCurveTo(80, 140, 90, 250); g.lineTo(100, 470); g.lineTo(412, 470); g.lineTo(422, 250); g.quadraticCurveTo(432, 140, 362, 110); g.lineTo(362, 60); g.stroke(); g.globalAlpha = .14; g.fill(); }
  else if (kind === "wallet") { g.fillStyle = "#ffd21f"; g.globalAlpha = .85; g.fillRect(0, 120, 512, 272); g.globalAlpha = 1; g.strokeStyle = "#ffd21f"; g.strokeRect(6, 120, 500, 272); }
  else if (kind === "door") { g.globalAlpha = .3; g.fillRect(0, 0, 512, 512); g.globalAlpha = 1; g.strokeRect(8, 8, 496, 496); g.beginPath(); g.arc(440, 256, 22, 0, 7); g.fill(); }
  else if (kind === "adtile") { g.globalAlpha = .28; g.fillRect(0, 0, 512, 512); g.globalAlpha = 1; g.lineWidth = 18; g.strokeRect(9, 9, 494, 494); g.globalAlpha = .8; g.fillRect(60, 300, 392, 60); g.fillRect(60, 390, 250, 50); smi(256, 160, 80); }
  else if (kind === "smpane") { frame(); smi(256, 200, 110); g.fillRect(90, 370, 332, 40); }
  else if (kind === "rivpane") { frame(); g.lineWidth = 8; g.beginPath(); g.arc(256, 190, 100, 0, 7); g.stroke(); g.fillRect(90, 370, 332, 40); g.beginPath(); g.moveTo(256, 20); g.lineTo(306, 70); g.lineTo(206, 70); g.fill(); }
  else if (kind === "sign") { g.globalAlpha = .9; g.lineWidth = 8; g.strokeRect(10, 180, 492, 150); g.fillRect(40, 236, 432, 38); }
  else frame();
  const T = new THREE.CanvasTexture(cv); T.colorSpace = THREE.SRGBColorSpace; return T;
}
for (const h of (C.holo3d || [])) {
  const col = new THREE.Color(h.color || "#5ff0ff"), root = grp(scene), inner = grp(root); let o;
  const add = {transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide};
  if (h.kind === "dome") { const r = h.r || .6;
    o = new THREE.Mesh(new THREE.SphereGeometry(r, 28, 14, 0, Math.PI*2, 0, Math.PI/2).rotateX(Math.PI/2), new THREE.MeshBasicMaterial({color: col, opacity: (h.opacity ?? .16), ...add}));
    o.add(new THREE.Mesh(o.geometry, new THREE.MeshBasicMaterial({color: col, wireframe: true, opacity: (h.opacity ?? .16) * 1.6, ...add})));
    o.add(new THREE.Mesh(new THREE.TorusGeometry(r, .018, 8, 48), new THREE.MeshBasicMaterial({color: col, opacity: .9, ...add})));
    const beam = new THREE.Mesh(new THREE.CylinderGeometry(r*.92, r*.92, .02, 32).rotateX(Math.PI/2), new THREE.MeshBasicMaterial({color: col, opacity: .5, ...add})); o.add(beam); }
  else if (h.kind === "ring") { const g = new THREE.TorusGeometry(h.r || .3, h.tube || .012, 8, 48); g.rotateX(Math.PI/2); g.rotateZ(Math.PI/2);
    o = new THREE.Mesh(g, new THREE.MeshBasicMaterial({color: col, opacity: h.opacity ?? .9, ...add})); }
  else if (h.kind === "motes") { o = grp(inner); o.userData.m = []; const n = h.n || 18, mm = new THREE.MeshBasicMaterial({color: col, opacity: .95, ...add});
    for (let i = 0; i < n; i++) { const b = new THREE.Mesh(new THREE.SphereGeometry(h.r || .025, 8, 6), mm); o.add(b); o.userData.m.push(b); } }
  else { const [w, hh] = h.size || [.8, .5], g = new THREE.PlaneGeometry(w, hh); g.rotateX(Math.PI/2); g.rotateZ(Math.PI/2);
    o = new THREE.Mesh(g, new THREE.MeshBasicMaterial({map: holoTex(h.tex, h.color), color: 0xffffff, opacity: h.opacity ?? .85, ...add}));
    const edge = new THREE.Mesh(g, new THREE.MeshBasicMaterial({color: col, opacity: .10, ...add})); o.add(edge); }
  if (h.kind !== "motes") inner.add(o);
  root.rotation.z = (h.yaw || 0) * D2R; inner.rotation.order = "ZYX"; inner.rotation.y = -(h.tilt || 0) * D2R;
  if (h.at) root.position.set(...h.at); H3[h.id || ("h" + H3L.length)] = root; H3L.push({h, root, inner, o});
}
function holo3d(t) {
  for (const {h, root, inner, o} of H3L) {
    root.visible = !h.on || (t >= h.on[0] && t < h.on[1]);
    if (h.keys) root.position.set(...sample(h.keys, t));
    if (h.spin) inner.rotation.x = sample(h.spin, t)[0] * D2R;
    if (h.scale) { const sc = sample(h.scale, t); inner.scale.set(h.kind === "ring" ? sc[0] : 1, sc[0], h.kind === "ring" ? sc[0] : (sc[1] ?? sc[0])); }
    const base = h.fade ? sample(h.fade, t)[0] : 1, pl = h.pulse ? 1 + h.pulse * Math.sin(t * 2.3 + (h.at ? h.at[0] : 0)) : 1;
    if (o.material) o.material.opacity = (h.opacity ?? (h.kind === "dome" ? .16 : .85)) * base * pl;
    if (h.kind === "motes") { const [x0, y0, z0] = h.from, [x1, y1, z1] = h.to, n = o.userData.m.length;
      o.userData.m.forEach((b, i) => { const u = ((t * (h.speed || .5) + i / n) % 1), w = Math.sin(i * 12.9898) * (h.spread || .15);
        b.position.set(x0 + (x1 - x0)*u + w, y0 + (y1 - y0)*u + w*.5, z0 + (z1 - z0)*u*u + Math.sin(u * 6 + i) * .03); b.visible = u < .96; }); }
  }
}
function draw(t) {""")
    inject("""  for (const name of Object.keys(PR)) placeProp(name, t);""", """  for (const name of Object.keys(PR)) placeProp(name, t);
  holo3d(t);""")
if OPT_HOLO3D and any(h.get("back") for h in cfg["holo3d"]):   # opt-in (2026-12-08 vref-A): pane "back": ["#tint", opacity, "#rim", rim px of 512]: a normal-blended tint behind the additive pane + a solid edge, so a pale pane reads against a white wall
    inject("""    const edge = new THREE.Mesh(g, new THREE.MeshBasicMaterial({color: col, opacity: .10, ...add})); o.add(edge); }""",
           """    const edge = new THREE.Mesh(g, new THREE.MeshBasicMaterial({color: col, opacity: .10, ...add})); o.add(edge);
    if (h.back) { const nb = {transparent: true, depthWrite: false, side: THREE.DoubleSide};
      const bk = new THREE.Mesh(g, new THREE.MeshBasicMaterial({color: new THREE.Color(h.back[0]), opacity: h.back[1], ...nb})); bk.position.x = -.004; bk.renderOrder = -1; o.add(bk); o.userData.back = bk;
      if (h.back[2]) { const cv = document.createElement("canvas"); cv.width = cv.height = 512; const q = cv.getContext("2d"); q.strokeStyle = h.back[2]; q.lineWidth = h.back[3] || 16;
        q.strokeRect(q.lineWidth / 2, q.lineWidth / 2, 512 - q.lineWidth, 512 - q.lineWidth); const T = new THREE.CanvasTexture(cv); T.colorSpace = THREE.SRGBColorSpace;
        const rm = new THREE.Mesh(g, new THREE.MeshBasicMaterial({map: T, ...nb})); rm.position.x = .002; o.add(rm); o.userData.rim = rm; } } }""")
    inject("""    if (o.material) o.material.opacity = (h.opacity ?? (h.kind === "dome" ? .16 : .85)) * base * pl;""",
           """    if (o.material) o.material.opacity = (h.opacity ?? (h.kind === "dome" ? .16 : .85)) * base * pl;
    if (o.userData.back) { o.userData.back.material.opacity = h.back[1] * base; if (o.userData.rim) o.userData.rim.material.opacity = base; }""")
if HOLO:
    hs = open(os.path.join(P, cfg.get("holo_script", "edit/_3d-redo/holo-panes.draft.js")), encoding="utf-8").read()
    for h in HOLO:   # opt-in: "svg": a brand file (e.g. the white lockup) inlined as markup, never redrawn or copied
        if h.get("svg"): h["svg_inline"] = open(os.path.expanduser(h["svg"]), encoding="utf-8").read()
    if cfg.get("holo_fonts"):   # opt-in: [[family, style, weight, path], ...] embedded as data: URIs (the brand font files, no copies on disk)
        import base64
        ff = "".join(f"@font-face{{font-family:'{f}';font-style:{st};font-weight:{w};font-display:block;src:url(data:font/woff2;base64,"
                     + base64.b64encode(open(os.path.expanduser(fp), "rb").read()).decode() + ")}" for f, st, w, fp in cfg["holo_fonts"])
        hs = "<style>" + ff + "</style>\n" + hs
    inject('window.__timelines["main"] = tl; tl.seek(0);\n</script>', 'window.__timelines["main"] = tl; tl.seek(0);\n</script>\n<script>window.HOLO = ' + json.dumps(HOLO) + ';</script>\n' + hs)
page = (page.replace("__DUR__", f"{DUR:.2f}").replace("__CLIPS__", "\n".join(clips)).replace("__TAGS__", tags)
        .replace("__CFG__", json.dumps(cfg)).replace("__SET__", json.dumps(setrows))
        .replace("__SHOTS__", json.dumps([dict(n=s["n"], a=s["a"], b=s["b"], **({"who": s["who"]} if OPT_FACES else {})) for s in shots])))
open(os.path.join(OUT, "index.html"), "w").write(page)
for fn, body in (("hyperframes.json", {"$schema": "https://hyperframes.heygen.com/schema/hyperframes.json", "paths": {"blocks": "compositions", "components": "compositions/components", "assets": "assets"}}),
                 ("meta.json", {"id": "hf_animatic", "name": f"{slug} 3D animatic"}),
                 ("package.json", {"name": "hf_animatic", "private": True, "type": "module", "scripts": {"dev": "npx --yes hyperframes@0.8.147 preview", "render": "npx --yes hyperframes@0.8.147 render"}})):
    p_ = os.path.join(OUT, fn)
    if not os.path.exists(p_): json.dump(body, open(p_, "w"), indent=1)
print(f"wrote {OUT}/index.html ({len(shots)} shots, {len(cfg['actors'])} actors, {len(cfg['props'])} props, {len(setrows)} set rows, {DUR:.1f} s)")
