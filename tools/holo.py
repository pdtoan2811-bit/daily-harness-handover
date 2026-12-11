#!/usr/bin/env python3
"""holo.py - the hologram VFX tool: authored in its OWN Hyperframes project, exported as a layer into the MAIN film project (one-way flow).

  python3 -I tools/holo.py track  SLUG [--dir hf_hologram] [--only SHOT ...]  (re-track only these shots, keep the rest; anchors `gq` = real glass corners at f0 when q is a patch of it)   static-anchor tracking (foreground masked) -> track.json + drift.json   (needs $HARNESS_HOME/venvs/cv: cv2)
  python3 -I tools/holo.py lab    SLUG [--dir hf_hologram] [--serve --port 3055]   build the hologram lab (Part 1 real shots, Part 2 scenes H1-H6); --serve = tools/studio.py
  python3 -I tools/holo.py export SLUG --to hf_main                   emit compositions/hologram.html (+ media) into the main project; the ONLY way the layer gets there
  python3 -I tools/holo.py main   SLUG [--to hf_main] [--serve --port 3056]    build the main project: real takes in film order (720p, keyframe/12) + the exported layer
  python3 -I tools/holo.py main   SLUG --final                       DELIVERY build in edit/hf_final (hf_main untouched): the ORIGINAL 1080x1920 takes copied into media/ (never the 720p review copies), review/vfx-todo/take labels OFF by construction, music/captions/hologram/cutscenes/end card as in hf_main, `behind` cutscenes use the full-res cut-out fg_<name>_hi.webm (run `matte SLUG --hires` first). Render: see skill the 'Delivery render' step
  python3 -I tools/holo.py cuts   SLUG [TAKE ...]                    print the real shot cuts of takes (ffmpeg scene detect; paste into holo-map.json take_meta)
  python3 -I tools/holo.py mix    SLUG [--to hf_main]                 offline mix check of the music bed vs the takes' dialogue (LU gap in speech spans, integrated LUFS, true peak)
  python3 -I tools/holo.py captions SLUG [--dir hf_hologram]          write edit/<dir>/captions.json from takes/*.lines.json (exact script words at the heard time); `main` renders them as compositions/captions.html (own sub-composition)
  python3 -I tools/holo.py colour SLUG [--dir hf_hologram] [--to hf_main] [--tag after] [--port 3056]  measure text colour vs the plate behind it from REAL snapshot pixels (WCAG; figures >=7:1, labels >=4.5:1) -> edit/<dir>/colour.json; `check` requires it fresh. Needs the main studio up
  python3 -I tools/holo.py matte  SLUG [ID ...]                      foreground matte (add --hires: re-cut the EXISTING masks on the full-res take -> fg_<name>_hi.webm 1080x1920 for `main --final`, no model run) (u2net_human_seg [+ depth], rembg venv) for the `behind` cutscenes of edit/<dir>/cutscenes.json -> media/matte_<name>/ + fg_<name>.webm (alpha); `main` composites the cutscene BETWEEN picture and cut-out
  python3 -I tools/holo.py check  SLUG [--dir hf_hologram] [--to hf_main]      kitcheck + standard-effect rules (exit 1 on any failure)

Per project (edit/hf_hologram/): holo-map.json (shots, takes, film order, events), anchors.json (static boxes + masks), layers.json (pane CONTENT), holo-style.json (optional
overrides of tools/holo/data/holo-style.json: opacity 0.6/0.52/0.88, feather 8 %, pool 1.7x, ...). Library: tools/holo/. """
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import hconf
import os, subprocess, sys, pathlib
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
from holo import build, check, core
a = sys.argv[1:]
if len(a) < 2 or a[0] not in ('track', 'lab', 'export', 'main', 'check', 'cuts', 'mix', 'captions', 'colour', 'matte'): sys.exit(__doc__)
cmd, slug = a[0], a[1]; opt = lambda n, d=None: a[a.index(n)+1] if n in a else d
lab_dir = opt('--dir', 'hf_hologram'); to = opt('--to', 'hf_main'); port = opt('--port')
def serve(d, p):
    if p is None: return
    subprocess.run(['python3', '-I', str(HERE/'studio.py'), slug, '--dir', d, '--port', p])
if cmd == 'track':
    cvpy = next((p for p in (os.environ.get('HOLO_PY'), hconf.venv_py('cv'), '/tmp/cvenv/bin/python') if p and os.path.exists(p)), None)
    if not cvpy: sys.exit('holo track: no python with cv2 (run tools/doctor.py --fix --extras)')
    P = HERE.parent/'projects'/slug; subprocess.run([cvpy, str(HERE/'holo'/'track.py'), str(P/'edit'/lab_dir), str(P/'takes')] + (a[a.index('--only')+1:] if '--only' in a else []), check=True)
elif cmd == 'lab': f, tot = build.lab(slug, lab_dir); print('lab ->', f, f'{tot:.1f}s'); serve(lab_dir, port if '--serve' in a else None)
elif cmd == 'export': _, tot, off = build.export(slug, to, lab_dir); print('export ->', f'edit/{to}/compositions/hologram.html', f'film {tot}s')
elif cmd == 'main':
    out, tot = build.main(slug, to, lab_dir, final='--final' in a); print('main ->', out, f'{tot}s'); print((out/'timeline.txt').read_text()); serve(to, port if '--serve' in a else None)
elif cmd == 'cuts':
    c = build.Ctx(slug, lab_dir)
    for k in (a[2:] or c.map['film_order']):
        f = c.takes/c.map['take_files'][k]
        if not f.exists(): print(k, 'not rendered'); continue
        o = subprocess.run(['ffmpeg', '-v', 'info', '-i', str(f), '-vf', "select='gt(scene,0.12)',showinfo", '-f', 'null', '-'], capture_output=True, text=True).stderr
        print(k, [float(x) for x in __import__('re').findall(r'pts_time:([0-9.]+)', o)])
elif cmd == 'mix':
    import json
    from holo import music
    c = build.Ctx(slug, lab_dir); off, tot = c.offsets(); out = c.edit/to; tot = round(tot + c.map.get('end_card', {}).get('dur', 0), 3)
    sp = json.load(open(out/'music.measured.json'))['spans']; r = music.measure(out/'media', off, tot, sp)
    for k, v in r.items(): print(f'  {k:32} {v}')
elif cmd == 'captions':
    import json
    from holo import captions
    c = build.Ctx(slug, lab_dir); caps = captions.build(c.takes, c.map['take_files'], c.map['film_order'])
    (c.dir/'captions.json').write_text(json.dumps({'_doc': 'generated by tools/holo.py captions; take-local seconds; edit text here to fix a line, `main` re-renders', 'caps': caps}, indent=1, ensure_ascii=False)); print('captions ->', len(caps), 'lines')
elif cmd == 'colour':
    from holo import colour
    colour.report(colour.measure(slug, lab_dir, to, opt('--tag', 'after'), int(opt('--port', 3056))))
elif cmd == 'matte':
    c = build.Ctx(slug, lab_dir); rpy = hconf.venv_py('rembg')
    if not os.path.exists(rpy): sys.exit('holo matte: needs the rembg venv (tools/doctor.py --fix --extras)')
    if '--hires' in a:
        for cid, cs in core.jload(c.dir/'cutscenes.json')['cutscenes'].items():
            if cs['mode'] == 'behind': subprocess.run([rpy, str(HERE/'holo'/'matte_hi.py'), str(c.takes/c.map['take_files'][cs['take']]), str(c.dir/'media'), '--t0', str(cs['take_start']), '--dur', str(round(cs['take_end']-cs['take_start'], 3)), '--name', cs['matte']['name']], check=True)
        sys.exit(0)
    for cid, cs in core.jload(c.dir/'cutscenes.json')['cutscenes'].items():
        if cs['mode'] != 'behind' or (a[2:] and cid not in a[2:]): continue
        m = cs['matte']; cmd_ = [rpy, str(HERE/'holo'/'matte.py'), str(c.takes/c.map['take_files'][cs['take']]), str(c.dir/'media'), '--t0', str(cs['take_start']), '--dur', str(round(cs['take_end']-cs['take_start'], 3)), '--name', m['name'], '--video', str(c.edit/to/'media'/f'{cs["take"]}.mp4')]
        if m.get('depth') is not None: cmd_ += ['--depth', str(m['depth'])]
        if m.get('general'): cmd_ += ['--general']
        if m.get('cabinet'): cmd_ += ['--cabinet']
        subprocess.run(cmd_, check=True)
elif cmd == 'check': sys.exit(check.run(slug, lab_dir, to))
