#!/usr/bin/env python3
"""blockout.py - FREE 3D blockout of a location from coverage.md, so every camera sees the SAME geometry (raccord + angles).

Why (The Bridge, 2026-12-06): a multi-angle location sheet drawn by an image model draws every panel on its own; the
white line ran across in some panels and lengthwise in others, lamps switched rails, Seedance copied the mix. Two seedream
passes (9 cr) never fixed it. A blockout in Higgsfield 3D Jutsu (hosted Blender, building + rendering cost 0 cr) rendered
from each camera id, then ONE gpt_image_2_6 high "repaint, keep every angle" pass (2 cr) held every panel.

  python3 -I tools/blockout.py SLUG check                 every camera id in coverage.md has a CAM row (free)
  python3 -I tools/blockout.py SLUG gen                   write assets/blockout/scene.py + render_<k>.py (bpy code)
  python3 -I tools/blockout.py SLUG compose               renders (assets/blockout/<id>.png, MAP.png) -> layout_sheet.png
  python3 -I tools/blockout.py SLUG local [--engine cycles|eevee|workbench]
                                                          gen + run it in LOCAL Blender (hconf.blender(), headless, CPU):
                                                          renders + bridge.glb + scene.blend in assets/blockout/, then compose
  python3 -I tools/blockout.py SLUG view [--port 8796]    serve a three.js viewer of the .glb (orbit it in a browser, LAN/VPN)
Local = the same Blender 5.2 as Higgsfield's hosted runner (owner, 2026-12-06: "do it in my PC with equivalent tech").

Then, in the chat (the hosted runner is an MCP tool, not a CLI):
  scene_builder_3d_create_project -> query (guards) -> run_python(scene.py) -> query_python(render_1.py), (render_2.py) ...
  -> get_artifact for each PNG -> curl into assets/blockout/<name>.png -> `compose` -> look at it (raccord: line, lamps,
  landmark) -> asset-prompts.md SHEET with `IMAGES: assets/blockout/layout_sheet.png` + the repaint prompt -> quote ->
  ledger -> assetgen.py --only N --model gpt_image_2_6. Recipe prompt: projects/2026-12-07-the-bridge/assets/asset-prompts.md SHEET 1 v3.

coverage.md section (metres; x = EAST, y = NORTH, z = UP; say what the origin is):
  ## BLOCKOUT (origin: the white line on the bridge axis)
  BOX  name | cx cy cz | sx sy sz | material [| rot rx ry rz] [| repeat n dx dy dz]
  CYL  name | cx cy cz | radius depth | material [| rot rx ry rz] [| repeat n dx dy dz]
  BALL name | cx cy cz | radius | material [| repeat n dx dy dz]        (a lamp head: material 'lamp' glows)
  CAM  id   | x y z | tx ty tz | lens_mm | sheet|close               (sheet = goes on the layout sheet)
  MAP       | cx cy | ortho_width                                      (top-down map camera, optional)
  FRAME 9:16                                                         (optional: portrait renders, lens on the frame HEIGHT,
                                                                      = the animatic + the takes; default 16:9 for old sheets)
  ROOM / SEE / AT / NEAR / ARC rows: read by tools/blockcheck.py (the numeric check), ignored here.
Materials (flat clay tones; the repaint adds the real look): wood steel stone white lamp clockface water dark paint chrome,
glass (see-through, one-way mirror) and frosted (a door window).
`check` = camera rows + tools/blockcheck.py (subjects in frame, moves = words, poses, props); run it before `local`.
A BOX named ceiling_int* is seen by the cameras but lets the flat light through and is hidden from the MAP.
Rules learned: render clay in FLAT light (night/fog renders read black); close framings carry no geometry, keep them
'close'; aim wides low enough that the key prop is in frame; model a landmark's SILHOUETTE (tower + roof), a plain slab
came back as a floating clock face; at most 5 renders per query (~30 s each, the runner deadline is ~5 min)."""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import hconf
import os, re, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
if len(sys.argv) < 3: sys.exit(__doc__)
slug, cmd = sys.argv[1], sys.argv[2]
P = os.path.join(HERE, "..", "projects", slug); OUT = os.path.join(P, "assets", "blockout")
cov = open(os.path.join(P, "assets", "coverage.md"), encoding="utf-8").read()
m = re.search(r"^## BLOCKOUT[^\n]*\n(.*?)(?=^## |\Z)", cov, re.S | re.M)
rows = [l.strip() for l in (m.group(1).splitlines() if m else []) if re.match(r"\s*(BOX|CYL|BALL|CAM|MAP)\b", l)]
cam_ids = sorted(set(re.findall(r"^- ([A-Z]+-C\d+) -", cov, re.M)), key=lambda s: (s.split("-C")[0], int(s.split("-C")[1])))
def f(s): return [float(x) for x in s.split()]
def parse():
    objs, cams, mp = [], {}, None
    for r in rows:
        kind, rest = r.split(None, 1); parts = [p.strip() for p in rest.split("|")]
        if kind == "CAM":
            cams[parts[0]] = dict(p=f(parts[1]), t=f(parts[2]), lens=float(parts[3]), sheet=(parts[4] if len(parts) > 4 else "sheet") == "sheet")
        elif kind == "MAP":
            c = f(parts[0]) if parts[0] else []; mp = dict(c=c or f(parts[1]), w=float((parts[2] if len(parts) > 2 else parts[-1])))
        else:
            o = dict(kind=kind, name=parts[0], loc=f(parts[1]), dim=f(parts[2]), mat=parts[3], rot=[0, 0, 0], rep=None)
            for extra in parts[4:]:
                k, v = extra.split(None, 1)
                if k == "rot": o["rot"] = f(v)
                if k == "repeat": n, *d = f(v); o["rep"] = (int(n), d)
            objs.append(o)
    return objs, cams, mp

def sheet3d():   # opt-in (2026-12-08, Marketing Museum): animatic.json "sheet3d" = how the Blender LAYOUT SHEET differs from the animatic
    # {pal: {material: "#hex"} (sheet-only tones, e.g. a plinth that must read apart from a white wall in flat light),
    #  world: ["#hex", strength], holo: true (hide the set_override boxes, draw the static holo3d panes/domes/motes as cyan glass),
    #  mat: {object: material}, cams: {ID: {p, t, lens, label}} (sheet-only views, not shot cameras), order: [ids incl. MAP]}. Absent = byte-identical output.
    import json; aj = os.path.join(P, "assets", "blockout", "animatic.json")
    if not os.path.exists(aj): return None, {}
    a = json.load(open(aj)); return a.get("sheet3d"), a
def _hexlin(h): return tuple(round((lambda v: v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4)(int(h[i:i + 2], 16) / 255), 4) for i in (1, 3, 5))

if cmd == "check":
    objs, cams, mp = parse(); errs = []
    if not m: errs.append("coverage.md has no '## BLOCKOUT' section")
    for c in cam_ids:
        if c not in cams: errs.append(f"{c}: in coverage.md camera list but no 'CAM {c} | ...' row")
    if not [c for c in cams.values() if c["sheet"]]: errs.append("no CAM marked 'sheet'")
    print("\n".join("ERROR " + e for e in errs) or f"ok: {len(objs)} shapes, {len(cams)} cameras ({sum(c['sheet'] for c in cams.values())} on the sheet), map={'yes' if mp else 'no'}")
    import subprocess   # the numeric check (free): what every shot camera actually sees, moves vs words, poses, props
    bc = subprocess.run([sys.executable, "-I", os.path.join(HERE, "blockcheck.py"), slug])
    sys.exit(1 if errs or bc.returncode else 0)

if cmd == "gen":
    objs, cams, mp = parse(); os.makedirs(OUT, exist_ok=True)
    pal = {"wood": (0.18, 0.12, 0.08), "steel": (0.12, 0.13, 0.14), "stone": (0.3, 0.29, 0.27), "white": (0.85, 0.85, 0.82),
           "lamp": (1.0, 0.95, 0.85), "clockface": (0.95, 0.92, 0.8), "water": (0.03, 0.04, 0.05), "dark": (0.06, 0.06, 0.06),
           "paint": (0.3, 0.34, 0.28), "chrome": (0.75, 0.75, 0.78), "glass": (0.6, 0.7, 0.75), "frosted": (0.85, 0.87, 0.88)}
    import json; _aj = os.path.join(P, "assets", "blockout", "animatic.json")
    if os.path.exists(_aj) and json.load(open(_aj)).get("shades"):   # opt-in (2026-12-08): per-surface shades {material: "#hex"} shared with the animatic (look.pal), sRGB -> linear for Blender
        _lin = lambda v: v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
        for _k, _h in json.load(open(_aj))["shades"].items(): pal[_k] = tuple(round(_lin(int(_h[i:i + 2], 16) / 255), 4) for i in (1, 3, 5))
    S3, A3 = sheet3d()
    if S3:
        for _k, _h in (S3.get("pal") or {}).items(): pal[_k] = _hexlin(_h)
        for cid, c in (S3.get("cams") or {}).items(): cams[cid] = dict(p=c["p"], t=c["t"], lens=float(c["lens"]), sheet=True)
        for o in objs: o["mat"] = (S3.get("mat") or {}).get(o["name"], o["mat"])   # per-object sheet material (a plinth in a darker room)
    L = ["import bpy, math", "from mathutils import Vector", "sc = bpy.context.scene", "M = {}",
         "def mat(n, c):", "    m = bpy.data.materials.new('MAT_' + n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']",
         "    b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = 0.8",
         "    if n == 'lamp': b.inputs['Emission Color'].default_value = (*c, 1); b.inputs['Emission Strength'].default_value = 8",
         "    if n in ('glass', 'frosted'): b.inputs['Alpha'].default_value = 0.15 if n == 'glass' else 0.6",
         "    M[n] = m",
         *[f"mat({k!r}, {v})" for k, v in pal.items()],
         "def put(o, name, m, rot):", "    o.name = name; o.data.materials.append(M[m]); o.rotation_euler = [math.radians(a) for a in rot]; return o"]
    data = [(o["kind"], o["name"], o["loc"], o["dim"], o["mat"], o["rot"], list(o["rep"] or (1, [0, 0, 0]))) for o in objs]
    L += [f"D = {data!r}",
          "for k, nm, loc, dim, m, rot, (n, d) in D:",
          "    for i in range(int(n)):",
          "        p = [loc[j] + i * d[j] for j in range(3)]; name = nm + (f'_{i}' if n > 1 else '')",
          "        if k == 'BOX': bpy.ops.mesh.primitive_cube_add(size=1, location=p)",
          "        elif k == 'CYL': bpy.ops.mesh.primitive_cylinder_add(radius=dim[0], depth=dim[1], location=p)",
          "        else: bpy.ops.mesh.primitive_uv_sphere_add(radius=dim[0], location=p)",
          "        o = put(bpy.context.active_object, name, m, rot)",
          "        if k == 'BOX': o.scale = dim",
          "        if nm.startswith('ceiling_int'):   # a ceiling the camera sees but light passes (flat clay light stays)",
          "            for v in ('visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_shadow', 'visible_volume_scatter'): setattr(o, v, False)"]
    if S3 and S3.get("holo"):   # the hologram set as the animatic draws it at rest (items with an 'on' window are moments, not set)
        HL = []
        for h in A3.get("holo3d", []):
            if "on" in h or h.get("kind") not in ("pane", "dome", "motes") or h.get("tex") == "needle": continue
            col = _hexlin(h.get("color", "#5ff0ff")); op = float(h.get("opacity", .9))
            if h["kind"] == "motes": HL.append(("motes", h["from"], h["to"], h.get("r", .03), col, op)); continue
            at = h.get("at") or h["keys"][0][1:4]
            if h["kind"] == "dome": HL.append(("dome", at, h["r"], 0, 0, col, op))
            else: HL.append(("pane", at, h["size"], h.get("yaw", 270), h.get("tilt", 0), col, op))
        L += [f"for nm in {A3.get('set_override', [])!r}:", "    if nm in bpy.data.objects: bpy.data.objects[nm].hide_render = True",
              "import bmesh", "HM = {}",
              "def hmat(c, op):",
              "    k = (c, round(op, 2))",
              "    if k in HM: return HM[k]",
              "    m = bpy.data.materials.new('MAT_holo'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']",
              "    b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Emission Color'].default_value = (*c, 1)",
              "    b.inputs['Emission Strength'].default_value = 1.2; b.inputs['Alpha'].default_value = max(.2, min(.6, op * .6)); HM[k] = m; return m",
              f"H = {HL!r}",
              "for h in H:",
              "    if h[0] == 'pane':",
              "        _, at, sz, yaw, tilt, c, op = h; bpy.ops.mesh.primitive_plane_add(size=1, location=at); o = bpy.context.active_object",
              "        o.scale = (sz[0], sz[1], 1); o.rotation_euler = (math.radians(90 - tilt), 0, math.radians(yaw + 90))",
              "    elif h[0] == 'dome':",
              "        _, at, r, _, _, c, op = h; bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=at); o = bpy.context.active_object",
              "        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -1e-4], context='VERTS'); bm.to_mesh(o.data); bm.free()",
              "    else:",
              "        _, a, b_, r, c, op = h",
              "        for i in range(7):",
              "            f = (i + .5) / 7; bpy.ops.mesh.primitive_uv_sphere_add(radius=r * 1.4, location=[a[j] + (b_[j] - a[j]) * f for j in range(3)])",
              "            o = bpy.context.active_object; o.name = 'holo_mote'; o.data.materials.append(hmat(c, 1.0))",
              "        continue",
              "    o.name = 'holo_' + h[0]; o.data.materials.append(hmat(c, op))"]
    C = {cid: (c["p"], c["t"], c["lens"]) for cid, c in cams.items()}
    L += [f"C = {C!r}",
          "for cid, (p, t, lens) in C.items():",
          "    cd = bpy.data.cameras.new('CAM_' + cid); cd.lens = lens; cd.clip_end = 400",
          "    co = bpy.data.objects.new('CAM_' + cid, cd); sc.collection.objects.link(co); co.location = p",
          "    co.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()"]
    if mp:
        L += [f"cd = bpy.data.cameras.new('CAM_MAP'); cd.type = 'ORTHO'; cd.ortho_scale = {mp['w']}",
              f"co = bpy.data.objects.new('CAM_MAP', cd); sc.collection.objects.link(co); co.location = ({mp['c'][0]}, {mp['c'][1]}, 60)"]
    L += ["w = bpy.data.worlds.new('WORLD_clay'); sc.world = w; w.use_nodes = True",
          "w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.55, 0.6, 0.68, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.2",
          *([f"w.node_tree.nodes['Background'].inputs['Color'].default_value = (*{_hexlin(S3['world'][0])!r}, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = {float(S3['world'][1])}"] if S3 and S3.get("world") else []),
          "sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = 8; sc.view_settings.view_transform = 'Standard'",
          f"result = {{'objects': len(bpy.data.objects), 'cams': {sorted(cams)!r}}}"]
    open(os.path.join(OUT, "scene.py"), "w").write("\n".join(L) + "\n")
    shots = [c for c in cams if cams[c]["sheet"]] + (["MAP"] if mp else [])
    portrait = bool(re.search(r"^FRAME\s+9:16", m.group(1) if m else "", re.M))
    for k in range(0, len(shots), 5):
        part = shots[k:k + 5]
        R = ["import bpy", "sc = bpy.context.scene", "out = []",
             f"for n in {part!r}:",
             "    sc.render.resolution_x, sc.render.resolution_y = (1024, 576) if n == 'MAP' else " + ("(432, 768)" if portrait else "(768, 432)"),
             "    sc.camera = bpy.data.objects['CAM_' + n]",
             "    for o in bpy.data.objects:",
             "        if o.name.startswith('ceiling_int'): o.hide_render = (n == 'MAP')",
             "    t = artifacts.file(name=n + '.png', media_type='image/png')",
             "    sc.render.filepath = str(t.path); sc.render.image_settings.media_type = 'IMAGE'; sc.render.image_settings.file_format = 'PNG'",
             "    bpy.ops.render.render(write_still=True); t.publish(); out.append(n)",
             "result = out"]
        open(os.path.join(OUT, f"render_{k // 5 + 1}.py"), "w").write("\n".join(R) + "\n")
    print(f"wrote {OUT}/scene.py ({len(L)} lines) + {math.ceil(len(shots) / 5)} render file(s) for {shots}")

if cmd == "compose":
    from PIL import Image, ImageDraw, ImageFont
    objs, cams, mp = parse()
    cap = {cid: re.search(rf"^- {re.escape(cid)} - ([^:]+):[^,]*?,? ?([\d.]+ m high)?", cov, re.M) for cid in cams}
    P_ = [(c, f"{c} {(cap[c].group(1).lower() if cap[c] else '').replace('looking ', '')}" + (f", {cap[c].group(2)}" if cap[c] and cap[c].group(2) else "")) for c in cams if cams[c]["sheet"]]
    S3, _ = sheet3d()
    if S3:
        P_ += [(cid, f"{cid} {c.get('label', '')}") for cid, c in (S3.get("cams") or {}).items()]
    if mp: P_.append(("MAP", "map (N up)"))
    if S3 and S3.get("order"): P_.sort(key=lambda x: S3["order"].index(x[0]) if x[0] in S3["order"] else 99)
    F = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 30)
    cols = 3 if len(P_) <= 6 else 4; rws = math.ceil(len(P_) / cols)
    portrait = bool(re.search(r"^FRAME\s+9:16", m.group(1) if m else "", re.M)); ar = (16, 9) if portrait else (9, 16)
    if portrait: cols = min(len(P_), 6); rws = math.ceil(len(P_) / cols)
    W, H, g, ch = 2720, 1536, 24, 64; pw = (W - 80 - (cols - 1) * g) // cols; ph = pw * ar[0] // ar[1]
    while rws * (ph + ch) + (rws - 1) * g > H - 60: pw -= 20; ph = pw * ar[0] // ar[1]
    sheet = Image.new("RGB", (W, H), (58, 58, 58)); d = ImageDraw.Draw(sheet)
    x0 = (W - cols * pw - (cols - 1) * g) // 2; y0 = (H - rws * (ph + ch) - (rws - 1) * g) // 2
    for i, (fn, c) in enumerate(P_):
        src = os.path.join(OUT, fn + ".png")
        if not os.path.exists(src): sys.exit(f"missing render {src}")
        x = x0 + (i % cols) * (pw + g); y = y0 + (i // cols) * (ph + ch + g); im = Image.open(src).convert("RGB")
        if fn == "MAP":
            dd = ImageDraw.Draw(im); w_, h_ = im.size
            dd.text((20, 10), "N", font=F, fill=(0, 0, 0)); dd.text((20, h_ // 2 - 15), "WEST", font=F, fill=(0, 0, 0)); dd.text((w_ - 110, h_ // 2 - 15), "EAST", font=F, fill=(0, 0, 0))
        if fn == "MAP" and portrait:   # letterbox the landscape map into the portrait panel (never crop: both rooms stay in)
            box = Image.new("RGB", (pw, ph), (58, 58, 58)); mh = pw * im.height // im.width; box.paste(im.resize((pw, mh)), (0, (ph - mh) // 2)); im = box
        sheet.paste(im.resize((pw, ph)), (x, y))
        d.rectangle((x, y + ph, x + pw, y + ph + ch), fill=(245, 245, 245)); d.text((x + 16, y + ph + 14), c[:60 if not portrait else 22], font=F, fill=(20, 20, 20))
    dst = os.path.join(OUT, "layout_sheet.png"); sheet.save(dst); print(f"wrote {dst} ({len(P_)} panels)")

BLENDER = hconf.blender()
if cmd == "local":
    import subprocess
    eng = sys.argv[sys.argv.index("--engine") + 1] if "--engine" in sys.argv else "cycles"
    subprocess.run([sys.executable, "-I", os.path.abspath(__file__), slug, "gen"], check=True)
    renders = sorted(x for x in os.listdir(OUT) if re.match(r"render_\d+\.py$", x))
    runner = os.path.join(OUT, "_local_run.py")
    open(runner, "w").write(f"""import bpy, os, sys
OUT = {OUT!r}
class _T:
    def __init__(s, name): s.path = os.path.join(OUT, name)
    def publish(s): pass
class artifacts:
    @staticmethod
    def file(name, media_type=None): return _T(name)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
g = {{'artifacts': artifacts}}
exec(open(os.path.join(OUT, 'scene.py')).read(), g)
sc = bpy.context.scene
eng = {eng!r}
if eng == 'cycles':
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 24; sc.cycles.use_denoising = True
elif eng == 'workbench':
    sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.color_type = 'MATERIAL'
for r in {renders!r}:
    src = open(os.path.join(OUT, r)).read().replace("sc = bpy.context.scene", "")
    exec(src, {{'bpy': bpy, 'sc': sc, 'artifacts': artifacts}})
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'scene.glb'), export_format='GLB', export_cameras=True, export_lights=False)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'scene.blend'))
print('LOCAL-DONE')
""")
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python", runner], capture_output=True, text=True)
    tail = "\n".join(l for l in (r.stdout + r.stderr).splitlines() if "Error" in l or "LOCAL-DONE" in l or "Traceback" in l)[-1500:]
    print(tail or (r.stdout + r.stderr)[-800:])
    if "LOCAL-DONE" not in r.stdout: sys.exit("local Blender run failed")
    subprocess.run([sys.executable, "-I", os.path.abspath(__file__), slug, "compose"], check=True)
    print(f"glb: {OUT}/scene.glb  blend: {OUT}/scene.blend")

if cmd == "view":
    import http.server, functools
    port = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else 8796
    html = os.path.join(OUT, "viewer.html")
    open(html, "w").write("""<!doctype html><html><head><meta charset=utf-8><title>blockout</title>
<script type=module src="https://ajax.googleapis.com/ajax/libs/model-viewer/4.0.0/model-viewer.min.js"></script>
<style>html,body{margin:0;height:100%;background:#2b2f36;font:14px system-ui;color:#ddd}model-viewer{width:100%;height:100%}
#h{position:fixed;left:12px;top:10px;background:#0008;padding:6px 10px;border-radius:6px}</style></head><body>
<div id=h>drag = orbit &middot; scroll = zoom &middot; right-drag = pan &middot; N = up/back of screen is NORTH when the line runs left-right</div>
<model-viewer src="scene.glb" camera-controls exposure="1.1" shadow-intensity="0.6" environment-image="neutral"
 camera-orbit="-35deg 70deg 40m" field-of-view="40deg" max-camera-orbit="auto auto 400m"></model-viewer></body></html>""")
    print(f"viewer: http://127.0.0.1:{port}/viewer.html")
    http.server.ThreadingHTTPServer(("0.0.0.0", port), functools.partial(http.server.SimpleHTTPRequestHandler, directory=OUT)).serve_forever()
