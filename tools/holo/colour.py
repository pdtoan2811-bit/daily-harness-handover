"""holo colour: MEASURE the legibility of every pane state from real `hyperframes snapshot` pixels (not from the CSS).
  python3 -I tools/holo.py colour SLUG [--dir hf_hologram] [--to hf_main] [--tag after] [--port 3056]
Per shot: a frame near the end of its window (the state is held), the DOM half (colour_dom.mjs: text boxes + computed colour of the live preview on --port),
then for every visible text box the INK pixel colour (mean of the 4 % most-extreme pixels) against the plate behind it (median of the box), WCAG ratio.
Figures (font >= figure_px_min or a stat/name/title) need >= 7:1, labels >= 4.5:1; ink darker than its plate fails outright. Writes edit/<dir>/colour.json
(+ snapshots/colour-<tag>/); `holo.py check` fails when it is missing, stale (hash of the generated CSS) or has a failing sample."""
import hashlib, json, pathlib, subprocess, sys
import numpy as np
from PIL import Image
from . import core, build
HF = str(pathlib.Path.home() / 'hyperframes/packages/cli/bin/hyperframes.mjs')
def lin(c): c = np.asarray(c, float) / 255; return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def lum(rgb): r = lin(rgb); return 0.2126 * r[..., 0] + 0.7152 * r[..., 1] + 0.0722 * r[..., 2]
def ratio(a, b): hi, lo = max(a, b), min(a, b); return (hi + .05) / (lo + .05)
def css_hash(ctx): return hashlib.sha1((core.css(ctx.st, core.shot_css(ctx.map, ctx.map['shots'])) + json.dumps(ctx.st['colour'], sort_keys=True)).encode()).hexdigest()[:12]
def times(ctx):
    off, _ = ctx.offsets(); out = {}
    for k, s in ctx.map['shots'].items():
        a = off[s['take']] + s['take_start']; b = off[s['take']] + s['take_end']; out[k] = (round(a + .25 if s.get('kind') == 'sign' else b - .5, 2), a, b)
    return out
FIG_CLS = ('kp-stat-fig', 'rname', 'kp-cf-tag-n', 'kp-initial', ' rl')
def sample(img, it, lim):
    H, W = img.shape[:2]; x0, y0 = max(int(it['x']) - 2, 0), max(int(it['y']) - 2, 0); x1, y1 = min(int(it['x'] + it['w']) + 2, W), min(int(it['y'] + it['h']) + 2, H)
    if x1 - x0 < 4 or y1 - y0 < 4: return None
    reg = img[y0:y1, x0:x1].reshape(-1, 3); L = lum(reg); med = np.median(reg, 0); Lb = float(lum(med)); n = max(int(len(L) * .04), 3); o = np.argsort(L)
    hi, lo = float(L[o[-n:]].mean()), float(L[o[:n]].mean()); light = hi - Lb >= Lb - lo; Li = hi if light else lo
    fig = it['fs'] >= lim['figure_px_min'] or any(k in str(it['cls']) for k in FIG_CLS); disp = it['fs'] >= lim['display_px_min']   # figure = stat number / name / big type; display (>=100 css px: the gas sign, big list numerals) = WCAG AA large text, 3:1
    need = lim['contrast.display_min'] if disp else lim['contrast.figure_min'] if fig else lim['contrast.label_min']; r = ratio(Li, Lb)
    return {'ink_L': round(Li, 3), 'bg_L': round(Lb, 3), 'ratio': round(r, 2), 'need': need, 'figure': fig, 'polarity': 'light' if light else 'DARK', 'pass': bool(light and r >= need)}
def measure(slug, lab_dir='hf_hologram', main_dir='hf_main', tag='after', port=3056):
    ctx = build.Ctx(slug, lab_dir); lim = ctx.st['_limits']; T = times(ctx); mp = ctx.edit / main_dir; snap = mp / 'snapshots' / f'colour-{tag}'; snap.mkdir(parents=True, exist_ok=True)
    ts = sorted({t for t, _, _ in T.values()}); tl = ','.join(str(t) for t in ts)
    subprocess.run(['node', HF, 'snapshot', str(mp), '--at', tl, '-o', str(snap), '--no-end', '--describe', 'false'], check=True, capture_output=True)
    frames = sorted(snap.glob('frame-*.png')); fmap = dict(zip(ts, frames)); dj = snap / 'dom.json'
    subprocess.run(['node', str(pathlib.Path(__file__).parent / 'colour_dom.mjs'), f'http://127.0.0.1:{port}/api/projects/{main_dir}/preview', str(dj), tl], check=True, capture_output=True)
    dom = {r['t']: r['items'] for r in json.load(open(dj))}; out = []
    for k, (t, a, b) in T.items():
        img = np.asarray(Image.open(fmap[t]).convert('RGB'))
        for it in dom[t]:
            if it['shot'] != k or it['op'] < .3: continue
            s = sample(img, it, lim)
            if s: out.append({'shot': k, 't': t, 'text': it['text'], 'cls': str(it['cls'])[:30], 'dom_color': it['color'], 'op': it['op'], 'fs': it['fs'], **s})
    res = {'tag': tag, 'hash': css_hash(ctx), 'samples': out}; (ctx.dir / ('colour.json' if tag == 'after' else f'colour-{tag}.json')).write_text(json.dumps(res, indent=1))
    return res
def report(res):
    bad = [s for s in res['samples'] if not s['pass']]
    for sh in dict.fromkeys(s['shot'] for s in res['samples']):
        rows = [s for s in res['samples'] if s['shot'] == sh]; print(f'  {sh}: ' + '  '.join(f"{s['text'][:14]!r} {s['ratio']}:{s['need']:g}{'' if s['pass'] else ' FAIL'}{'(DARK)' if s['polarity'] == 'DARK' else ''}" for s in rows))
    print(f'colour: {len(res["samples"])} samples, {len(bad)} fail, min figure {min([s["ratio"] for s in res["samples"] if s["figure"]] or [0])}:1, min label {min([s["ratio"] for s in res["samples"] if not s["figure"]] or [0])}:1')
