#!/usr/bin/env python3
"""animatic.py - a playable 3D ANIMATIC of the whole short: the blockout set (blockout.py) + stand-in actors and props
moving to the brief's timing, every generated shot from its own camera with its move, real-screen inserts and the end
card as cards, the lines as subtitles. Free, local (Blender 5.2.5 Cycles CPU, nice 19, 12 threads; ffmpeg).
owner, 2026-12-06: "build the 3d + mockup scene so that it fits the script and shot and let play it like video".

  python3 -I tools/animatic.py SLUG stills      one frame from the middle of every shot -> assets/blockout/animatic_stills.png (~20 s)
  python3 -I tools/animatic.py SLUG render      all frames (fps from animatic.json, 12 = animatic rate) + assemble
  python3 -I tools/animatic.py SLUG assemble    frames + insert cards + subtitles -> assets/blockout/animatic.mp4

Needs: assets/blockout/scene.blend (blockout.py SLUG local), assets/blockout/animatic.json (actors, props, shot cameras;
see The Bridge for the format), brief.md shot table (| n | a-b | grp | picture | line | ... |), edit/inserts.json labels.
What it is for: check blocking, screen direction, eyelines, prop states and the cut's rhythm BEFORE a take is paid for,
and give takes a positions reference. It is not a look: stand-ins are mannequins."""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import hconf
import os, sys, re, json, subprocess, math
HERE = os.path.dirname(os.path.abspath(__file__))
if len(sys.argv) < 3: sys.exit(__doc__)
slug, cmd = sys.argv[1], sys.argv[2]
P = os.path.join(HERE, "..", "projects", slug); B = os.path.join(P, "assets", "blockout")
BLENDER = hconf.blender()
cfg = json.load(open(os.path.join(B, "animatic.json")))
FPS = cfg.get("fps", 12); W, H = cfg.get("size", [432, 768])
brief = open(os.path.join(P, "brief.md"), encoding="utf-8").read()
shots = []
for m in re.finditer(r"^\|\s*(\d+)\s*\|\s*([\d.]+)-([\d.]+)\s*\|\s*(\w+)\s*\|([^|]*)\|([^|]*)\|", brief, re.M):
    n = m.group(1)
    if any(s["n"] == n for s in shots): continue
    line = m.group(6).strip(); q = re.findall(r'"([^"]+)"', line)
    who = re.match(r"(TAKE|VO)\s+(\w+)", line)
    shots.append(dict(n=n, a=float(m.group(2)), b=float(m.group(3)), grp=m.group(4), line=" ".join(q).replace("*", ""),
                      who=(who.group(2).replace("antagonist_1", "smiley") if who else ("" if not line.startswith("CARD") else "card"))))
ai = [s for s in shots if cfg["shots"].get(s["n"])]

def blender_script(mode):
    return f'''
import bpy, math, json
from mathutils import Vector
C = json.loads({json.dumps(json.dumps(cfg))})
FPS = {FPS}; MODE = {mode!r}; OUT = {B!r}; AI = {json.dumps([(s["n"], s["a"], s["b"]) for s in ai])}
sc = bpy.context.scene
sc.render.fps = FPS; sc.render.resolution_x, sc.render.resolution_y = {W}, {H}
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 6; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 2
sc.render.image_settings.file_format = 'PNG'
w = sc.world.node_tree.nodes['Background']; w.inputs['Color'].default_value = (0.16, 0.18, 0.22, 1); w.inputs['Strength'].default_value = 0.8
for o in list(bpy.data.objects):
    if o.name.startswith('lamp_head_N'):
        ld = bpy.data.lights.new('L_' + o.name, 'POINT'); ld.energy = 220; ld.color = (1.0, 0.6, 0.3); ld.shadow_soft_size = 0.3
        lo = bpy.data.objects.new('L_' + o.name, ld); sc.collection.objects.link(lo); lo.location = o.location
def F(t): return round(t * FPS)
def mat(name, c, emit=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = 0.6
    if emit: b.inputs['Emission Color'].default_value = (*c, 1); b.inputs['Emission Strength'].default_value = emit
    return m
def empty(name, parent=None, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.parent = parent; e.location = loc; return e
def prim(kind, name, parent, loc, size, m, rot=(0, 0, 0)):
    if kind == 'box': bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
    elif kind == 'cyl': bpy.ops.mesh.primitive_cylinder_add(radius=size[0], depth=size[1], vertices=16, location=(0, 0, 0))
    else: bpy.ops.mesh.primitive_uv_sphere_add(radius=size[0], segments=16, ring_count=10, location=(0, 0, 0))
    o = bpy.context.active_object; o.name = name; o.parent = parent; o.location = loc; o.rotation_euler = [math.radians(a) for a in rot]
    if kind == 'box': o.scale = size
    o.data.materials.append(m); return o
A = {{}}
for name, a in C['actors'].items():
    h = a['height'] / 1.75; mt, ml, mh = mat(name + '_torso', a['torso']), mat(name + '_legs', a['legs']), mat(name + '_head', a['head'], 0.6 if a['look'] == 'smiley' else 0)
    root = empty('ACT_' + name); hip = empty(name + '_hip', root, (0, 0, 0.92 * h))
    for s in (1, -1): prim('cyl', name + '_leg', root, (0, 0.1 * s, 0.46 * h), (0.07, 0.92 * h), ml)
    prim('cyl', name + '_torso', hip, (0, 0, 0.3 * h), (0.17 if a['look'] != 'woman' else 0.15, 0.62 * h), mt)
    head = empty(name + '_headpivot', hip, (0, 0, 0.66 * h))
    prim('ball', name + '_head', head, (0, 0, 0.13 * h), (0.16 if a['look'] == 'smiley' else 0.11,), mh)
    if a['look'] == 'smiley':
        k = mat('ink', (0.02, 0.02, 0.02))
        for s in (1, -1): prim('ball', 'eye', head, (0.15, 0.055 * s, 0.17 * h), (0.026,), k)
        prim('box', 'smile', head, (0.155, 0, 0.09 * h), (0.02, 0.13, 0.02), k)
        prim('box', 'bowtie', hip, (0.17, 0, 0.6 * h), (0.02, 0.12, 0.05), mat('red', (0.7, 0.03, 0.03)))
    else:
        prim('ball', name + '_hair', head, (-0.045, 0, 0.17 * h), (0.1,), mat(name + '_hair', a['hair']))  # behind + above: a face must show
        k = mat(name + '_eye', (0.02, 0.02, 0.02))
        for s in (1, -1): prim('ball', 'eye', head, (0.1, 0.035 * s, 0.14 * h), (0.014,), k)
        prim('box', 'nose', head, (0.11, 0, 0.12 * h), (0.02, 0.012, 0.03), mh)
    arms = {{}}
    for side, s in (('L', 1), ('R', -1)):
        pv = empty(name + '_arm' + side, hip, (0, 0.21 * s, 0.58 * h)); arms[side] = pv
        prim('cyl', name + '_armmesh', pv, (0, 0, -0.3 * h), (0.05, 0.6 * h), mt)
    for t, x, y, z, yaw, bend in a['keys']:
        root.location = (x, y, z); root.rotation_euler = (0, 0, math.radians(yaw)); root.keyframe_insert('location', frame=F(t)); root.keyframe_insert('rotation_euler', frame=F(t))
        hip.rotation_euler = (0, math.radians(bend), 0); hip.keyframe_insert('rotation_euler', frame=F(t))
    for part, keys in a.get('parts', {{}}).items():
        for t, p, b, c in keys:
            if part == 'head': head.rotation_euler = (0, math.radians(b), 0); head.keyframe_insert('rotation_euler', frame=F(t))
            else:
                side = part[-1]; s = 1 if side == 'L' else -1; pv = arms[side]
                pv.rotation_euler = (math.radians(-c) * s, math.radians(p), 0); pv.keyframe_insert('rotation_euler', frame=F(t))
    A[name] = dict(root=root, keys=a['keys'], h=h, yaw=a['keys'][0][4])
def actor_at(name, t):
    ks = A[name]['keys']
    if t <= ks[0][0]: return ks[0]
    for k0, k1 in zip(ks, ks[1:]):
        if k0[0] <= t <= k1[0]:
            u = (t - k0[0]) / max(1e-6, k1[0] - k0[0]); return [k0[i] + (k1[i] - k0[i]) * u for i in range(6)]
    return ks[-1]
def hand_pos(name, hand, t, size):
    _, x, y, z, yaw, bend = actor_at(name, t); h = A[name]['h']; c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    lx, ly, lz = {{'R': (0.12, -0.27, 0.45 * h + 0.0), 'L': (0.12, 0.27, 0.45 * h), 'chest': (0.32, 0.12, 1.22 * h)}}[hand]
    return (x + lx * c - ly * s, y + lx * s + ly * c, z + lz), yaw
for name, p in C['props'].items():
    m = mat(name, p['color'], p.get('glow', 0))
    o = prim('box', name, None, (0, 0, 0), p['size'], m)
    if name == 'tablet':
        for t in sorted(set([k[0] for k in A[p['follow']]['keys']])):
            pos, yaw = hand_pos(p['follow'], 'chest', t, p['size']); o.location = pos; o.rotation_euler = (0, math.radians(-25), math.radians(yaw + 90))
            o.keyframe_insert('location', frame=F(t)); o.keyframe_insert('rotation_euler', frame=F(t))
        continue
    keys = p['keys']; times = []
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        times.append((t0, v0))
        if v0 == 'hand' and v1 == 'hand':
            for k in A[p['follow']]['keys']:
                if t0 < k[0] < t1: times.append((k[0], 'hand'))
    times.append(tuple(keys[-1])); times.sort(key=lambda kv: kv[0])
    for t, v in times:
        if v == 'hand':
            pos, yaw = hand_pos(p['follow'], p['hand'], t, p['size']); o.location = pos; o.rotation_euler = (0, 0, math.radians(yaw))
        else:
            o.location = v[:3]; o.rotation_euler = [math.radians(a) for a in v[3:]]
        o.keyframe_insert('location', frame=F(t)); o.keyframe_insert('rotation_euler', frame=F(t))
    if 'swing' in p:
        t0, t1, amp = p['swing']; t = t0; i = 0
        while t <= t1:
            pos, yaw = hand_pos(p['follow'], p['hand'], t, p['size'])
            o.rotation_euler = (0, math.radians(amp * (1 if i % 2 else -1)), math.radians(yaw)); o.keyframe_insert('rotation_euler', frame=F(t)); t += 0.45; i += 1
    if p.get('lid'):
        t_flat = keys[-2][0]; x, y, z = keys[-2][1][:3]
        flat = empty(name + '_flat', None, (x, y, 0)); mk = mat('chrome', (0.8, 0.8, 0.82)); mf = mat('foam', (0.35, 0.35, 0.36)); hole = mat('hole', (0.01, 0.01, 0.01))
        prim('box', 'fbase', flat, (0, 0, 0.06), (0.5, 0.4, 0.12), m)
        for s in (1, -1): prim('box', 'latch', flat, (0.13 * s, -0.205, 0.1), (0.05, 0.015, 0.04), mk)
        prim('box', 'foam', flat, (0, 0, 0.121), (0.46, 0.36, 0.002), mf)
        for i in range(12):
            if i % 2 == (i // 6) % 2: prim('box', 'slot', flat, (-0.17 + (i % 6) * 0.068, -0.08 + (i // 6) * 0.16, 0.123), (0.05, 0.11, 0.002), hole)
        hinge = empty(name + '_hinge', flat, (0, 0.2, 0.12)); prim('box', 'lid', hinge, (0, -0.2, 0.02), (0.5, 0.4, 0.04), m)
        lo, l1, ang = p['lid_open']
        for t, a_ in ((0, 0), (lo, 0), (l1, -ang)): hinge.rotation_euler = (math.radians(a_), 0, 0); hinge.keyframe_insert('rotation_euler', frame=F(t))
        for ob, before, after in ((o, False, True), (flat, True, False)):
            for ch in [ob] + list(ob.children_recursive):
                ch.hide_render = before; ch.keyframe_insert('hide_render', frame=F(t_flat) - 1)
                ch.hide_render = after; ch.keyframe_insert('hide_render', frame=F(t_flat))
for n, a, b in AI:
    s = C['shots'][n]; cd = bpy.data.cameras.new('S' + n); cd.lens = s['lens']; cd.clip_end = 400; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36  # full-frame camera on its side: 36 mm across the 9:16 HEIGHT (HORIZONTAL made every lens ~1.8x too wide)
    cam = bpy.data.objects.new('SHOT_' + n, cd); sc.collection.objects.link(cam); tgt = empty('TGT_' + n)
    if s.get('orbit') or s.get('shake'):   # same maths as animatic_hf.py: eased u, true arc around orbit.c, deterministic handheld jitter; one key per frame
        import math
        for fr in range(F(a), F(b) + 1):
            t = fr / FPS; u = min(1, max(0, (t - a) / (b - a))); u = u*u*(3 - 2*u)
            L = lambda p, q: [p[i] + (q[i] - p[i])*u for i in range(3)]; p_ = L(s['p0'], s['p1']); t_ = L(s['t0'], s['t1'])
            if s.get('orbit'):
                o = s['orbit']; ang = math.radians(o['a0'] + (o['a1'] - o['a0'])*u); p_ = [o['c'][0] + o['r']*math.cos(ang), o['c'][1] + o['r']*math.sin(ang), p_[2]]
            if s.get('shake'):
                k = s['shake']; p_ = [p_[0] + k*(math.sin(t*7.1) + .5*math.sin(t*13.7)), p_[1] + k*(math.sin(t*6.3 + 1) + .5*math.sin(t*15.1)), p_[2] + k*(math.sin(t*8.9 + 2) + .5*math.sin(t*11.3))]
            cam.location = p_; tgt.location = t_; cam.keyframe_insert('location', frame=fr); tgt.keyframe_insert('location', frame=fr)
    else:
        for t, p_, t_ in ((a, s['p0'], s['t0']), (b, s['p1'], s['t1'])):
            cam.location = p_; tgt.location = t_; cam.keyframe_insert('location', frame=F(t)); tgt.keyframe_insert('location', frame=F(t))
    c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    mk = sc.timeline_markers.new('S' + n, frame=F(a)); mk.camera = cam
os_ = __import__('os'); os_.makedirs(OUT + '/frames', exist_ok=True)
if MODE == 'stills':
    for n, a, b in AI:
        sc.frame_set(F((a + b) / 2)); sc.camera = bpy.data.objects['SHOT_' + n]
        sc.render.filepath = OUT + '/frames/still_' + n.zfill(2) + '.png'; bpy.ops.render.render(write_still=True)
else:
    for n, a, b in AI:
        sc.camera = bpy.data.objects['SHOT_' + n]; sc.frame_start, sc.frame_end = F(a), F(b) - 1
        sc.render.filepath = OUT + '/frames/S' + n.zfill(2) + '_'; bpy.ops.render.render(animation=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT + '/animatic.blend')
print('ANIMATIC-DONE')
'''

def run_blender(mode):
    sp = os.path.join(B, "_animatic_run.py"); open(sp, "w").write(blender_script(mode))
    r = subprocess.run(["nice", "-n", "19", BLENDER, "-b", os.path.join(B, "scene.blend"), "-t", "12", "--python", sp], capture_output=True, text=True)
    errs = [l for l in (r.stdout + r.stderr).splitlines() if "Error" in l or "Traceback" in l or "line " in l][-12:]
    if "ANIMATIC-DONE" not in r.stdout: sys.exit("blender failed:\n" + "\n".join(errs) + "\n" + (r.stderr[-1500:]))

def card(path, tag, text):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (W, H), (12, 38, 46)); d = ImageDraw.Draw(im)
    fb = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22); fr = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 22)
    d.rectangle((28, 60, 28 + d.textlength(tag, font=fb) + 24, 98), fill=(250, 180, 100)); d.text((40, 66), tag, font=fb, fill=(20, 20, 20))
    import textwrap; y = 140
    for ln in textwrap.wrap(text, 30): d.text((32, y), ln, font=fr, fill=(235, 235, 235)); y += 32
    im.save(path)

def assemble():
    ins = json.load(open(os.path.join(P, "edit", "inserts.json"))) if os.path.exists(os.path.join(P, "edit", "inserts.json")) else {}
    seg = os.path.join(B, "frames", "_seg"); os.makedirs(seg, exist_ok=True); lst = []
    for s in shots:
        out = os.path.join(seg, f"{s['n'].zfill(2)}.mp4"); dur = s["b"] - s["a"]
        if cfg["shots"].get(s["n"]):
            src = os.path.join(B, "frames", f"S{s['n'].zfill(2)}_%04d.png")
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(FPS), "-start_number", str(round(s["a"] * FPS)), "-i", src,
                            "-t", f"{dur:.3f}", "-vf", f"fps=24,scale={W}:{H}", "-c:v", "libx264", "-pix_fmt", "yuv420p", out], check=True)
        else:
            lab = (ins.get(s["n"], {}) or {}).get("label", "REAL SCREEN")
            tag = "END CARD" if s["who"] == "card" or "END CARD" in lab else "REAL READ"
            png = os.path.join(seg, f"{s['n'].zfill(2)}.png"); card(png, tag, re.sub(r"^(REAL READ|END CARD):\s*", "", lab))
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-loop", "1", "-framerate", "24", "-i", png, "-t", f"{dur:.3f}",
                            "-c:v", "libx264", "-pix_fmt", "yuv420p", out], check=True)
        lst.append(f"file '{out}'")
    lp = os.path.join(seg, "list.txt"); open(lp, "w").write("\n".join(lst) + "\n")
    raw = os.path.join(seg, "raw.mp4")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lp, "-c", "copy", raw], check=True)
    def ts(t): return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"
    ass = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "", "[V4+ Styles]",
           "Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, Alignment, MarginL, MarginR, MarginV, BorderStyle, Outline, Shadow",
           "Style: Sub,DejaVu Sans,20,&H00FFFFFF,&H00000000,&H80000000,1,2,20,20,70,1,2,0",
           "Style: Lab,DejaVu Sans Mono,15,&H0080E0FF,&H00000000,&H80000000,1,7,12,12,12,3,1,0", "", "[Events]",
           "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    for s in shots:
        cam = cfg["shots"].get(s["n"]); lab = f"S{s['n']} {s['a']:.1f}-{s['b']:.1f}s " + (f"{s['grp']} {cam['lens']}mm" if cam else "INSERT")
        ass.append(f"Dialogue: 0,{ts(s['a'])},{ts(s['b'])},Lab,,0,0,0,,{lab}")
        if s["line"] and s["who"] != "card": ass.append(f"Dialogue: 0,{ts(s['a'])},{ts(s['b'])},Sub,,0,0,0,,{s['who'].upper()}: {s['line']}")
    ap = os.path.join(seg, "subs.ass"); open(ap, "w").write("\n".join(ass) + "\n")
    out = os.path.join(B, "animatic.mp4")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", raw, "-vf", f"ass={ap}", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], check=True)
    print(f"wrote {out} ({shots[-1]['b']:.1f} s, {len(shots)} shots, {len(ai)} rendered)")

if cmd == "stills":
    run_blender("stills")
    from PIL import Image, ImageDraw, ImageFont
    fs = sorted(f for f in os.listdir(os.path.join(B, "frames")) if f.startswith("still_")); cols = 8; tw, th = W // 2, H // 2
    sheet = Image.new("RGB", (cols * tw, math.ceil(len(fs) / cols) * th), (30, 30, 30)); d = ImageDraw.Draw(sheet)
    F_ = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
    for i, f in enumerate(fs):
        x, y = (i % cols) * tw, (i // cols) * th; sheet.paste(Image.open(os.path.join(B, "frames", f)).convert("RGB").resize((tw, th)), (x, y))
        d.text((x + 6, y + 4), "S" + f[6:8].lstrip("0"), font=F_, fill=(255, 220, 120))
    sheet.save(os.path.join(B, "animatic_stills.png")); print(f"wrote {B}/animatic_stills.png ({len(fs)} shots)")
elif cmd == "render":
    run_blender("render"); assemble()
elif cmd == "assemble":
    assemble()
