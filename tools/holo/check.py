"""holo check: kitcheck + the STANDARD-EFFECT rules (each is a note the owner gave). Exit 1 on any failure. Pure python (no cv2)."""
import json, math, os, pathlib, re, subprocess
from . import core, build
DATA = core.DATA
def run(slug, lab_dir='hf_hologram', main_dir='hf_main'):
    ctx = build.Ctx(slug, lab_dir); st = ctx.st; m = ctx.map; bad = []; ok = []
    def chk(c, msg): (ok if c else bad).append(msg)
    # 1 style ranges
    lim = st['_limits']
    for k in ('opacity.body', 'opacity.media', 'opacity.text'):
        a, b = k.split('.'); lo, hi = lim[k]; chk(lo <= st[a][b] <= hi, f'style {k}={st[a][b]} within {lo}-{hi}')
    chk(lim['feather_pct'][0] <= st['feather_pct'] <= lim['feather_pct'][1], f'feather {st["feather_pct"]}% within {lim["feather_pct"]}')
    chk(lim['pool.width_x'][0] <= st['pool']['width_x'] <= lim['pool.width_x'][1], f'pool spread {st["pool"]["width_x"]}x pane width')
    chk(st['no_border'] and st['open_at_once'] and st['wan_face']['uniform_scale'] and not st['wan_face']['coded_animation'], 'flags: no border, open-at-once, wan uniform, no coded animation on Wan')
    # 2 generated layer: css + markup rules
    off, total = ctx.offsets(); start_of = lambda k: off[m['shots'][k]['take']] + m['shots'][k]['take_start']
    layer = build.layer_composition(ctx, total, start_of); css = core.css(st, core.shot_css(m, m['shots']))
    # 1b COLOUR: a hologram is light on glass. Tokens (light warm ink, dark faint scrim), the generated CSS (no dark ink literal, ink never inherited) and the MEASURED pixels (holo.py colour -> colour.json)
    from . import colour
    co = st['colour']; hx = lambda h: [int(h.lstrip('#')[i:i+2], 16) for i in (0, 2, 4)]; L = lambda h: float(colour.lum(hx(h)))
    chk(L(co['ink']) >= lim['ink.luminance_min'], f'colour ink {co["ink"]} luminance {L(co["ink"]):.2f} >= {lim["ink.luminance_min"]} (ink is light, never dark)')
    chk(L(co['ink_soft']) >= lim['ink_soft.luminance_min'] and L(co['ink_soft']) < L(co['ink']), f'colour ink-soft {co["ink_soft"]} luminance {L(co["ink_soft"]):.2f} >= {lim["ink_soft.luminance_min"]} and softer than ink')
    chk(L(co['accent']) >= lim['accent.luminance_min'], f'colour accent {co["accent"]} luminance {L(co["accent"]):.2f} >= {lim["accent.luminance_min"]}')
    chk(hx(co['ink'])[0] >= hx(co['ink'])[1] >= hx(co['ink'])[2], 'colour ink is warm (R >= G >= B: the take\'s practical light, not cold white)')
    chk(co['scrim']['opacity_max'] <= lim['scrim.opacity_max'][1] and L(co['scrim']['color']) <= .05, f'colour scrim {co["scrim"]["color"]} at {co["scrim"]["opacity_max"]} <= {lim["scrim.opacity_max"][1]} (a faint dark scrim, not a card)')
    sc = np_blend = [(a * co['scrim']['opacity_max'] + b * (1 - co['scrim']['opacity_max'])) for a, b in zip(hx(co['scrim']['color']), hx(co['worst_backdrop']))]
    a_ink = st['opacity']['text']; ink_eff = [a_ink * a + (1 - a_ink) * b for a, b in zip(hx(co['ink']), sc)]; r = colour.ratio(float(colour.lum(ink_eff)), float(colour.lum(sc)))
    chk(r >= lim['contrast.figure_min'], f'colour static: ink over the scrim on the worst backdrop {co["worst_backdrop"]} = {r:.1f}:1 >= {lim["contrast.figure_min"]}')
    dark = []
    for sel, body in re.findall(r'([^{}]*\.pa[^{}]*)\{([^{}]*)\}', css):
        for prop, val in re.findall(r'(?<![-\w])(color|fill)\s*:\s*(#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\))', body):
            rgb = hx('#' + ''.join(ch * 2 for ch in val[1:4]) if len(val) == 4 else val[:7]) if val[0] == '#' else [int(float(x)) for x in re.findall(r'[\d.]+', val)[:3]]
            if L('#%02x%02x%02x' % tuple(rgb)) < .35: dark.append(f'{sel.strip()[:40]} {prop}:{val}')
    chk(not dark, f'colour: no dark ink literal in pane CSS {dark[:3] or ""}')
    chk('--k-ink:var(--holo-ink)' in css and re.search(r'\.pa \.face\{[^}]*color:var\(--holo-ink\)', css) and re.search(r'\.pa \.kp-stat-fig[^{]*\{color:var\(--holo-ink\)', css), 'colour: pane ink is explicit (.face and figures set --holo-ink; a figure never inherits the host page colour, which was black in main)')
    cp = ctx.dir/'colour.json'
    if not cp.exists(): bad.append('colour: no colour.json (run holo.py colour SLUG: measures real snapshot pixels)')
    else:
        cj0 = core.jload(cp); chk(cj0['hash'] == colour.css_hash(ctx), 'colour.json is current (re-run holo.py colour if the CSS or colour tokens changed)')
        waived = {k for k, s in m['shots'].items() if s.get('colour_waiver')}; fails = [s for s in cj0['samples'] if not s['pass'] and s['shot'] not in waived]
        chk(not fails, f'colour measured: {len(cj0["samples"])} text samples, ink vs the plate behind it (figures >= {lim["contrast.figure_min"]}:1, display >= {lim["contrast.display_min"]}:1, labels >= {lim["contrast.label_min"]}:1, never darker than the plate) ' + (f'FAILS {[(s["shot"], s["text"][:12], s["ratio"]) for s in fails[:4]]}' if fails else ''))
        for k in waived: ok.append(f'colour waiver {k}: {m["shots"][k]["colour_waiver"]}')
    chk(len(re.findall(r'<div\b', layer)) == len(re.findall(r'</div>', layer)), 'layer markup balanced (every <div> closed: an open .pa swallows the next pane)')
    chk(re.search(r'\.pa \.glass\{[^}]*border:0', css) and not re.search(r'\.pa \.(glass|gm)\{[^}]*(box-shadow|outline)', css), 'no border / box-shadow / outline on the pane glass')
    av = st['avatar']; lim_t = lim['avatar.tint_mix']; chk(lim_t[0] <= av['tint_mix'] <= lim_t[1], f'avatar tint_mix {av["tint_mix"]} within {lim_t} (toward the ink, never monochrome, face stays recognisable)')
    chk(lim['avatar.scan_opacity'][0] <= av['scan_opacity'] <= lim['avatar.scan_opacity'][1] and lim['avatar.glow'][0] <= av['glow'] <= lim['avatar.glow'][1], f'avatar scan {av["scan_opacity"]} and glow {av["glow"]} within limits')
    if ctx.layers.get('avatar'):
        fa = core.f_pane('x', 'P', ctx.layers, ctx.curves); fb = core.f_pane('x', 'C', ctx.layers, ctx.curves)
        chk(all(re.search(r'class="kp-initial holo-av[^"]*"', f) and all(f'class="{k}"' in f for k in ('av-glow', 'av-disc', 'av-tint', 'av-scan', 'av-sweep', 'av-rim')) for f in (fa, fb)), 'avatar: every avatar carries the projected-light classes (glow, disc, tint, scan, sweep, rim) on the profile card and the search card')
        avr = ' '.join(re.findall(r'[^{}]*holo-av[^{}]*\{[^}]*\}', css)); chk(avr and not re.search(r'(?<![-\w])(border|outline)\s*:\s*[^;}]*(solid|\dpx)|box-shadow\s*:\s*0 0 0 \d', avr) and 'box-shadow:none' in avr, 'avatar: no solid ring (no border/outline/ring box-shadow; the rim is a feathered gradient)')
        chk('.av-sweep' in layer and 'avShimmer' in layer and 'requestAnimationFrame' not in layer, 'avatar: one shimmer sweep via the timeline (no requestAnimationFrame)')
    chk('mask-composite:intersect' in css and 'mask-image' in css, 'feathered edge mask present')
    n = sum(1 for s in m['shots'].values() if s.get('kind', 'pane') != 'sign'); chk(layer.count('class="spill pool"') == n, f'radial pool under every pane and ghost ({n}; a lit gas sign is a prop, it has none)')
    SETTLE = {'leanAB': .55, 'leanBC': .75, 'leanCS': .55, 'typeC': .85, 'rows': .7, 'stats': .7}   # seconds a content change needs to finish landing
    for k, s in m['shots'].items():
        kind = s.get('kind', 'pane'); verbs = [e['do'] for e in s['events']]; chk(verbs.count('rise') <= 1, f'{k}: at most one rise')
        if kind == 'pane' and s['init'] != 'wan' and 'rise' not in verbs: chk('open' in verbs, f'{k}: returning pane OPENS AT ONCE (no rise, no fade)')
        if kind == 'ghost':
            ev = [e for e in s['events'] if e['do'] == 'rise']; chk(bool(ev) and ev[0].get('opacity', 1) <= .65, f'{k}: ghost rises once and sits at <= .65 opacity ({ev[0].get("opacity") if ev else None})')
        if kind == 'sign':
            fo = [e for e in s['events'] if e['do'] == 'flickerOut']; chk(bool(fo) and fo[0]['at'] >= .3 and 'rise' not in verbs, f'{k}: sign is lit >= 0.3 s before it dies, no rise/beam')
        d = s['take_end'] - s['take_start']; seq = sorted((e for e in s['events'] if e['do'] in SETTLE), key=lambda e: e['at'])
        for i, e in enumerate(seq):
            end = seq[i+1]['at'] if i+1 < len(seq) else d; hold = end - (e['at'] + SETTLE[e['do']])
            chk(hold >= st['state_min_hold_s'] - 0.01, f'{k}: state after {e["do"]} holds {hold:.2f}s (>= {st["state_min_hold_s"]})')
        if 'wan' in s:  # no coded animation on Wan; uniform scale on screen
            chk(not re.search(rf"#{k}[ _]?(rows|wan)'?[^;]*(to|fromTo)\(", layer) and f"'#{k}_wan'" not in layer, f'{k}: no tween on the Wan face')
            H = ctx.track[k][0]['H']; P = lambda x, y: ((H[0]*x+H[1]*y+H[2])/(H[6]*x+H[7]*y+1), (H[3]*x+H[4]*y+H[5])/(H[6]*x+H[7]*y+1))
            a = P(320, 400); sx = math.dist(a, P(321, 400)); sy = math.dist(a, P(320, 399)); w = s['wan']; asp = w['src_w']/w['src_h']; got = (w['w']*sx)/(w['h']*sy)
            chk(abs(got/asp-1) < .08, f'{k}: Wan on-screen aspect {got:.3f} vs source {asp:.3f} (uniform within 8%)')
    # 3 tracking drift
    dp = ctx.dir/'drift.json'
    if dp.exists():
        for k, d in json.load(open(dp)).items():
            if d['mode'] == 'static': chk(d['static_mean_px'] <= lim['static_anchor_drift_mean_px'] or d['used'] == 'object-baseline' and d['baseline_mean_px'] <= lim['static_anchor_drift_mean_px'], f'{k}: drift mean {min(d["static_mean_px"], d["baseline_mean_px"])} px <= {lim["static_anchor_drift_mean_px"]} ({d["used"]})')
    else: bad.append('no drift.json (run holo.py track)')
    # 4 kit parts
    P = core.jload(DATA/'kit'/'parts.json'); KIT = pathlib.Path(os.path.expanduser(os.environ.get('HARNESS_KIT') or P['kit_root'])); tok = (DATA/'kit'/'tokens.css').read_text()
    allowed = {c.lower() for c in re.findall(r'#[0-9a-fA-F]{3,8}\b', tok)} | {c.lower() for c in P.get('allowed_extra_colours', {})}
    face = core.f_pane('x', 'A', ctx.layers, ctx.curves)
    for L in P['layers']:
        key = L['layer'].split()[0]; chk((KIT/L['source']).exists(), f'kit source exists: {L["source"]}'); css_txt = ''
        for c in L['css']:
            k, mine = KIT/c, DATA/'kit'/'css'/pathlib.Path(c).name
            chk(k.exists() and mine.exists() and k.read_bytes() == mine.read_bytes(), f'kit css identical to source: {c}'); css_txt += mine.read_text() if mine.exists() else ''
        mk = re.search(rf'<!--kit:{key}-->(.*?)<!--/kit:{key}-->', face, re.S).group(1)
        for cls in L['classes']: chk(re.search(rf'class="[^"]*\b{re.escape(cls)}\b', mk) and re.search(rf'\.{re.escape(cls)}\b', css_txt), f'{key}: kit class {cls} used + defined')
        cols = {c.lower() for c in re.findall(r'#[0-9a-fA-F]{3,8}\b', mk)} | {x.lower() for x in re.findall(r'rgba?\([^)]*\)', mk)}
        chk(not (cols - allowed), f'{key}: only kit-token colours {sorted(cols - allowed) or ""}')
    # 4b captions (subtitles): own sub-composition, exact lines, two lines at most, nothing overlapping, no speaker label
    cj = ctx.dir/'captions.json'
    if cj.exists():
        caps = core.jload(cj)['caps']; off2, _ = ctx.offsets(); spans = sorted((off2[c['take']] + c['start'], off2[c['take']] + c['end'], c['text']) for c in caps)
        chk(all(len(c['text']) <= 66 for c in caps), f'captions: {len(caps)} lines, each <= 66 characters (two lines at most)')
        chk(all(spans[i][1] <= spans[i+1][0] + 1e-6 for i in range(len(spans)-1)), 'captions: no two overlap in film time')
        chk(all(b - a >= .7 for a, b, _ in spans), 'captions: each stays >= 0.7 s')
        chk(not any(re.match(r'^[A-Z]{3,}:', c['text']) for c in caps) and not any(re.search(re.escape(__import__('hconf').brand()['say_as'].split('-')[0]) + r'[- ]|\bdot [a-z]-[a-z]\b', c['text'], re.I) for c in caps), 'captions: no speaker label, no phonetic spelling')
    # 5 main project: layer is the exported one, review media 720p
    mp = ctx.edit/main_dir
    if (mp/'index.html').exists():
        h = (mp/'index.html').read_text(); chk('data-composition-src="compositions/hologram.html"' in h and 'class="pa"' not in h and 'kp-' not in h, f'{main_dir}: hologram only via the exported sub-composition (no hand-copied pane markup)')
        chk((mp/'compositions'/'hologram.html').read_text() == layer, f'{main_dir}: exported layer is current (re-run holo.py export if stale)')
        if cj.exists():
            ec = m.get('end_card', {}).get('dur', 0); chk('data-composition-src="compositions/captions.html"' in h and (mp/'compositions'/'captions.html').exists() and (mp/'compositions'/'captions.html').read_text() == build.captions_composition(ctx, round(total + ec, 3), off),
                                                      f'{main_dir}: captions only via compositions/captions.html and it is current (re-run holo.py main if stale)')
        for v in [x for x in sorted((mp/'media').glob('*.mp4')) if main_dir != 'hf_final' or x.stem in m['film_order']]:
            hgt = min(int(x) for x in subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', str(v)], capture_output=True, text=True).stdout.strip().split(',')); (chk(hgt >= 1080, f'{main_dir}/media/{v.name} FINAL: original take copy, short side {hgt}px >= 1080') if main_dir == 'hf_final' else chk(hgt <= st['review_media']['height'], f'{main_dir}/media/{v.name} short side {hgt}px <= {st["review_media"]["height"]}'))
    if (mp/'index.html').exists():   # end card: its own sub-composition, real brand logo, no placeholder text anywhere in the main project
        ecp = mp/'compositions'/'endcard.html'
        if m.get('end_card'):
            chk(ecp.exists() and 'data-composition-src="compositions/endcard.html"' in (mp/'index.html').read_text(), f'{main_dir}: end card is its own sub-composition (kit scene.endflight)')
            chk(not any('placeholder' in p.read_text().lower() for p in [mp/'index.html', ecp] if p.exists()), f'{main_dir}: no PLACEHOLDER text in the main index or the end card')
    if (mp/'index.html').exists() and m.get('end_card'):   # BRAND KIT: end card, logo, fonts and colours come from the studio brand index (owner, 2026-12-10: never redraw)
        from . import brand
        cached = brand.read(mp); chk(cached is not None, f'{main_dir}: brand.json present (holo.py main resolves the end-card parts through the studio brand index)')
        if cached:
            live = {k: {'path': str(brand.resolve(v['id'])), 'sha256': brand.sha(brand.resolve(v['id']))} for k, v in cached.items()}
            drift = [k for k in cached if cached[k]['path'] != live[k]['path'] or cached[k]['sha256'] != live[k]['sha256']]
            chk(not drift, f'{main_dir}: brand.json matches the studio brand index now (path + sha256) {drift or ""}')
            chk(cached['scene']['id'] == 'scene.endflight' and all(brand.sha(pathlib.Path(cached['scene']['path']).parent/n) == h for n, h in cached['scene'].get('engine_files', {}).items()), f'{main_dir}: end card engine is the kit scene.endflight (wake.py, endflight_src.html, scenetokens.css hashes)')
            for k in ('font_inter', 'font_serif', 'font_mono'):
                f = mp/'fonts'/pathlib.Path(cached[k]['path']).name; chk(f.exists() and brand.sha(f) == cached[k]['sha256'], f'{main_dir}: {f.name} is the brand index font')
            if ecp.exists():
                from . import endcard; wake, _ = endcard.kit(ctx); e = m['end_card']; t0 = round(sum(ctx.dur(k) for k in m['film_order']), 3)
                chk(ecp.read_text() == endcard.composition(ctx, e, t0, e['dur'], round(t0 + e['dur'], 3)), f'{main_dir}: endcard.html is exactly what the kit engine generates (nothing hand-edited or redrawn)')
                ect = ecp.read_text(); tok = {c.lower() for c in wake.TOK.values()} | {'#000', '#fff'}; eacc = {wake.TOK.get(e['end'].get(k), e['end'].get(k, '')).lower() for k in ('accent', 'accent2')}
                lit = {c.lower() for c in re.findall(r'#[0-9a-fA-F]{3,8}\b', re.sub(r'<style>.*?</style>', '', ect, flags=re.S))}
                chk(all(wake.TOK.get(e['end'].get(k), e['end'].get(k, '')).lower() in tok for k in ('accent', 'accent2')), f'{main_dir}: end card accent colours are kit tokens (--sc-*), not invented')
                chk('<img' not in ect or any(h['sha256'] == brand.sha(mp/'media'/pathlib.Path(h['path']).name) for h in (cached['logo'],) if (mp/'media'/pathlib.Path(h['path']).name).exists()), f'{main_dir}: any logo on the end card is the brand index lockup (hash), never a redraw')
                chk(e['dur'] >= endcard.need(e) - .01, f'{main_dir}: end card length {e["dur"]} s >= the kit card length {endcard.need(e)} s')
    for o in ok: print('  ok  ', o)
    for b in bad: print('  FAIL', b)
    print(f'holo check: {len(ok)} ok, {len(bad)} FAIL'); return 1 if bad else 0
