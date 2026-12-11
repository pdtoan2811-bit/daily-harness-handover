"""holo endcard: the END CARD (shot 32) as its own sub-composition (compositions/endcard.html) in the main film project, built ONLY from the studio brand kit
(owner, 2026-12-10: "no check the kit in /studio - learn this and improve the harness"). The kit's end card is scene.endflight (brand index: chart flight through a
glass card -> lead line, one hot word, rolling slot, glass search bar typing the brand; default since 2026-12-08, RULE "End card = endflight unless the owner says otherwise").
We import the kit's own engine (wake.endflight + endflight_src.html + scenetokens.css, resolved through tools/holo/brand.py), pass only its documented params
(lead, hot, nouns, brand, accent/accent2 from kit tokens), copy the kit's fonts, and write the resolved ids/paths/hashes to brand.json. Nothing here is drawn by us.
Params = holo-map.json end_card {dur, shot, end:{lead,hot,nouns,brand,accent,accent2,hud,months}}. Length = the kit's own: 4.0 s (+0.6 s per noun past 3)."""
import importlib.util, pathlib, shutil
from . import brand
W, H = 1080, 1920

def kit(ctx):
    """import the kit's wake.py from the path the brand index gives (never a copy)"""
    p = brand.resolve('scene.endflight'); spec = importlib.util.spec_from_file_location('kit_wake', p); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m, p

def need(ec): return 4.0 + .6 * max(0, len(ec['end'].get('nouns', [1, 2, 3])) - 3)

def composition(ctx, ec, t, d, total):
    wake, _ = kit(ctx); e = dict(ec['end'])
    for k in ('accent', 'accent2'):                      # token names (--sc-*) from the kit's scenetokens.css, never literals
        if str(e.get(k, '')).startswith('--sc-'): e[k] = wake.TOK[e[k]]
    assert d >= need(ec) - .01, f'holo endcard: the kit card needs dur >= {need(ec)} s, map says {d}'
    html, js = wake.endflight('ef', e, t, d)
    css = ("@font-face{font-family:'Inter';font-weight:100 900;src:url(fonts/inter-0.woff2) format('woff2')}\n@font-face{font-family:'Instrument Serif';font-style:italic;src:url(fonts/instrumentserif-4.woff2) format('woff2')}\n"
           "@font-face{font-family:'Plex Mono';src:url(fonts/ibmplexmono-5.woff2) format('woff2')}\n" + wake.TOKENS + wake._EF_CSS + "\n#ef_stage{position:absolute;inset:0;overflow:hidden;font-family:'Inter',system-ui,sans-serif}\n")
    body = (f'<div id="endcard" class="clip" data-start="{t:.3f}" data-duration="{d:.3f}" data-track-index="1" data-ground="dark" data-style="premium" '
            f'style="position:absolute;left:0;top:0;width:{W}px;height:{H}px;overflow:hidden;background:var(--sc-void)">{html}</div>')
    return (f'<template id="endcard-template">\n<style>{css}</style>\n<div id="endcard-root" data-composition-id="endcard" data-width="{W}" data-height="{H}" data-duration="{total}" '
            f'style="position:absolute;left:0;top:0;width:{W}px;height:{H}px">\n{body}\n</div>\n<script>\n(function(){{\nvar tl = gsap.timeline({{ paused: true }});\n' + '\n'.join(js) +
            f'\ntl.to({{}}, {{ duration: {total} }}, 0);\nwindow.__timelines = window.__timelines || {{}}; window.__timelines["endcard"] = tl;\n}})();\n</script>\n</template>\n')

def media(ctx, out):
    """kit fonts (brand index font.*) -> <out>/fonts; resolved ids + paths + sha256 -> <out>/brand.json (check.py compares them with the index)"""
    info = brand.resolve_all(); (out/'fonts').mkdir(exist_ok=True)
    for k in ('font_inter', 'font_serif', 'font_mono'): shutil.copy(info[k]['path'], out/'fonts'/pathlib.Path(info[k]['path']).name)
    wake, p = kit(ctx); info['scene']['engine_files'] = {n: brand.sha(p.parent/n) for n in ('wake.py', 'endflight_src.html', 'scenetokens.css')}
    brand.write(out, info); return info
