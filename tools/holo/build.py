"""holo build: lab project (hf_hologram), layer export (compositions/hologram.html) and the main project (hf_main). Imports core.py."""
import json, os, pathlib, re, shutil, subprocess
from . import core
ROOT = pathlib.Path(__file__).resolve().parents[2]
GSAP = '<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>'

class Ctx:
    def __init__(self, slug, lab_dir='hf_hologram'):
        self.slug = slug; self.P = ROOT/'projects'/slug; self.edit = self.P/'edit'; self.dir = self.edit/lab_dir; self.takes = self.P/'takes'
        self.map = core.jload(self.dir/'holo-map.json'); self.layers = core.jload(self.dir/'layers.json'); self.st = core.style_for(self.dir)
        self.track = core.jload(self.dir/'track.json') if (self.dir/'track.json').exists() else {}
        self.curves, self.arc = core.curves_for(self.st, self.layers)
    def dur(self, take):
        if not (self.takes/self.map['take_files'][take]).exists(): return self.map['take_meta'][take]['dur_prompt']   # not rendered yet: the slate holds the prompt's length
        o = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(self.takes/self.map['take_files'][take])], capture_output=True, text=True).stdout
        return round(float(o), 2)
    def offsets(self):
        t = 0.0; out = {}
        for k in self.map['film_order']: out[k] = t; t += self.dur(k)
        return out, round(t, 3)

def copy_layer_media(ctx, dest):
    """pictures the pane content uses (layers.json `_media`, from projects/<slug>/assets/holo: crops of the project's props) -> <dest>/media"""
    dest = pathlib.Path(dest); dest.mkdir(parents=True, exist_ok=True)
    for n in ctx.layers.get('_media', []): shutil.copy(ctx.P/'assets'/'holo'/n, dest/n)

def panes_and_js(ctx, start_of, lab_geo=False):
    """pane elements + timeline calls for every tracked shot. start_of(key) = the shot's start on the target timeline (film time or lab time)."""
    html = ''; js = ''
    for k, s in ctx.map['shots'].items():
        d = round(s['take_end'] - s['take_start'], 3); t0 = start_of(k); rows = ctx.track[k]
        if 'fly' in s: rows = core.fly_rows(rows, s['fly'], s['take_start'])   # parametric flight from the wall anchor toward the camera (map shot key `fly`)
        kind = s.get('kind', 'pane')   # pane (hologram UI, default) | ghost (Pepper's-ghost prop, lit lines) | sign (lit gas letters)
        if s['init'] == 'wan': face = f'<video id="{k}_wan" class="clip wan" data-start="{t0:.3f}" data-duration="{d:.3f}" data-media-start="0" data-track-index="4" src="media/{s["wan"]["src"]}" muted playsinline></video>'
        elif s['init'] == 'ghost': face = core.f_ghost(f'{k}_f', ctx.layers['ghost'])
        elif s['init'] == 'sign': face = core.f_sign(f'{k}_f', ctx.layers['sign'])
        else: face = core.f_pane(f'{k}_f', s['init'], ctx.layers, ctx.curves)
        html += core.pane(k, rows[0]['H'], t0, d, face, ctx.st, s['geo'], kind, s['box'] if s.get('fit') else None, timed=s['init'] != 'wan')
        if s['init'] == 'wan': js += f"gsap.set('#{k}',{{autoAlpha:0}}); tl.set('#{k}',{{autoAlpha:1}},{t0:.3f}).set('#{k}',{{autoAlpha:0}},{t0+d:.3f});\n"   # untimed wrapper (the Wan <video> inside is the timed element): window from the timeline
        js += f"track('{k}',{t0 - s['take_start']:.3f},{core.kf_json(rows)});\n" + core.events_js(k, s['events'], t0) + (f"\ntl.to('#{k} .spill',{{opacity:0,duration:{s['fly']['dur']*.6:.2f},ease:'sine.inOut'}},{t0 + s['fly']['at']:.3f});" if 'fly' in s else '') + f"\nbreathe('{k}',{t0:.3f},{t0+d:.3f});\n"
    return html, js

def layer_composition(ctx, total, start_of):
    html, js = panes_and_js(ctx, start_of); css = core.css(ctx.st, core.shot_css(ctx.map, ctx.map['shots']))
    return (f'<template id="hologram-template">\n<style>{css}</style>\n<div id="hologram-root" data-composition-id="hologram" data-width="{ctx.map["w"]}" data-height="{ctx.map["h"]}" data-duration="{total}" '
            f'style="position:absolute;left:0;top:0;width:{ctx.map["w"]}px;height:{ctx.map["h"]}px">\n{html}\n</div>\n<script>\n(function(){{\nvar tl = gsap.timeline({{ paused: true }});\n{core.runtime_js(ctx.st, ctx.arc)}\n{js}\n'
            f'tl.to({{}}, {{ duration: {total} }}, 0);\nwindow.__timelines = window.__timelines || {{}}; window.__timelines["hologram"] = tl;\n}})();\n</script>\n</template>\n')

def export(slug, to, lab_dir='hf_hologram'):
    """emit the self-contained hologram LAYER into edit/<to>: compositions/hologram.html + media/<wan> + holo-export.json; returns the host element"""
    ctx = Ctx(slug, lab_dir); off, total = ctx.offsets(); out = ctx.edit/to; (out/'compositions').mkdir(parents=True, exist_ok=True); (out/'media').mkdir(exist_ok=True)
    start_of = lambda k: off[ctx.map['shots'][k]['take']] + ctx.map['shots'][k]['take_start']
    (out/'compositions'/'hologram.html').write_text(layer_composition(ctx, total, start_of)); copy_layer_media(ctx, out/'media')
    for s in ctx.map['shots'].values():
        if 'wan' in s: shutil.copy(ctx.dir/'media'/s['wan']['src'], out/'media'/s['wan']['src'])
    info = {'generated_by': 'tools/holo.py export', 'from': str(ctx.dir.relative_to(ROOT)), 'film_total': total, 'shots': {k: round(start_of(k), 3) for k in ctx.map['shots']}}
    (out/'holo-export.json').write_text(json.dumps(info, indent=1))
    return (f'<div id="hologram-host" data-composition-id="hologram" data-composition-src="compositions/hologram.html" data-start="0" data-duration="{total}" data-track-index="6" '
            f'data-width="{ctx.map["w"]}" data-height="{ctx.map["h"]}" style="position:absolute;left:0;top:0;width:{ctx.map["w"]}px;height:{ctx.map["h"]}px"></div>'), total, off

def captions_composition(ctx, total, off):
    """compositions/captions.html: the spoken lines as lower-third subtitles in their OWN sub-composition (toggle: html{--captions:none} in index.html, or drop the host).
    Source = edit/<lab>/captions.json (python3 -I tools/holo.py captions SLUG: the script words at the time each take's audio says them, clamped, de-phoneticised)."""
    caps = core.jload(ctx.dir/'captions.json')['caps']; html = ''; js = ''
    for n, c in enumerate(caps):
        t = off[c['take']] + c['start']; d = round(c['end'] - c['start'], 3); fd = min(.16, d/4)
        html += f'<div id="cap{n}" class="clip cap" data-start="{t:.3f}" data-duration="{d:.3f}" data-track-index="2"><span>{c["text"]}</span></div>\n'
        js += f"gsap.set('#cap{n}',{{opacity:0}}); tl.to('#cap{n}',{{opacity:1,duration:{fd:.2f},ease:'sine.out'}},{t:.3f}).to('#cap{n}',{{opacity:0,duration:{fd:.2f},ease:'sine.in'}},{t+d-fd:.3f});\n"
    css = ("@font-face{font-family:'Instrument Serif';font-style:italic;src:url(fonts/instrumentserif-4.woff2) format('woff2')}\n"
           ".cap{display:var(--captions,block);position:absolute;left:96px;right:96px;bottom:400px;text-align:center;font-family:'Instrument Serif',Georgia,serif;font-style:italic;font-size:62px;line-height:1.14;"
           "letter-spacing:-.005em;color:#f6f1e7;text-wrap:balance;text-shadow:0 2px 3px rgba(0,0,0,.6),0 8px 34px rgba(0,0,0,.75)}\n")
    return (f'<template id="captions-template">\n<style>{css}</style>\n<div id="captions-root" data-composition-id="captions" data-width="{ctx.map["w"]}" data-height="{ctx.map["h"]}" data-duration="{total}" '
            f'style="position:absolute;left:0;top:0;width:{ctx.map["w"]}px;height:{ctx.map["h"]}px">\n{html}</div>\n<script>\n(function(){{\nvar tl = gsap.timeline({{ paused: true }});\n{js}'
            f'tl.to({{}}, {{ duration: {total} }}, 0);\nwindow.__timelines = window.__timelines || {{}}; window.__timelines["captions"] = tl;\n}})();\n</script>\n</template>\n')

def encode_review(src, dst, height=720, gop=12):
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(src), '-vf', f'scale=-2:{height}', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '23', '-g', str(gop), '-keyint_min', str(gop), '-sc_threshold', '0', '-pix_fmt', 'yuv420p', '-an', str(dst)], check=True)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(src), '-vn', '-c:a', 'aac', '-b:a', '128k', str(dst).replace('.mp4', '.m4a')], check=True)

def link_original(src, dst):
    """--final: the ORIGINAL take (never re-encoded) is COPIED byte-for-byte into media/ (a symlink pointing outside the project renders as BLACK); its audio is stream-copied to .m4a"""
    dst = pathlib.Path(dst)
    if dst.is_symlink() or dst.exists(): dst.unlink()
    shutil.copy2(src, dst)
    a = dst.with_suffix('.m4a')
    if not a.exists() or a.stat().st_mtime < pathlib.Path(src).stat().st_mtime: subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(src), '-vn', '-c:a', 'copy', str(a)], check=True)

def main(slug, to='hf_main', lab_dir='hf_hologram', final=False):
    """the MAIN film project: real takes in film order + the hologram layer as a sub-composition (generated ONLY by export()).
    final=True (holo.py main SLUG --final): DELIVERY build in edit/hf_final (to is ignored): the original 1080x1920 takes (copied, not re-encoded), no review labels / vfx-todo boxes / take labels, the full-res matte cut-out."""
    if final: to = 'hf_final'
    ctx = Ctx(slug, lab_dir); host, total, off = export(slug, to, lab_dir); out = ctx.edit/to; (out/'media').mkdir(exist_ok=True)
    for f in ('hyperframes.json', 'package.json'): shutil.copy(ctx.dir/f, out/f)
    if final:
        for f in ('music.json', 'brand.json'):
            if (ctx.edit/'hf_main'/f).exists(): shutil.copy(ctx.edit/'hf_main'/f, out/f)
    (out/'meta.json').write_text(json.dumps({'id': to, 'name': 'MAIN film project: real takes + the exported hologram layer (holo.py main)'}))
    body = ''; table = []; M = ctx.map; meta = M['take_meta']
    for k in M['film_order']:
        d = ctx.dur(k); t = off[k]; src = ctx.takes/M['take_files'][k]; v = out/'media'/f'{k}.mp4'
        if src.exists() and final: link_original(src, v)
        if src.exists():   # real take: (re-)encode the 720p review copy when missing or older than the take, so a re-rendered take is picked up by the next run
            if not final and (not v.exists() or v.stat().st_mtime < src.stat().st_mtime): encode_review(src, v, ctx.st['review_media']['height'], ctx.st['review_media']['keyframe_every'])
            body += (f'<video id="v{k}" class="clip" style="position:absolute;inset:0;width:1080px;height:1920px;object-fit:cover" data-start="{t:.3f}" data-duration="{d:.3f}" data-media-start="0" data-track-index="0" src="media/{k}.mp4" muted playsinline></video>\n'
                     f'<audio id="a{k}" data-start="{t:.3f}" data-duration="{d:.3f}" data-media-start="0" data-track-index="3" src="media/{k}.m4a"></audio>\n')
        else:              # missing take: a labelled slate of the right length, never a broken build
            body += (f'<div id="slate{k}" class="clip slate" data-start="{t:.3f}" data-duration="{d:.3f}" data-track-index="0"><b>Take {k}</b>shots {meta[k]["shots"]}<i>rendering . . . {d:.2f}s</i></div>\n')
        if not final: body += f'<div id="tk{k}" class="clip tklab" data-start="{t:.3f}" data-duration="{d:.3f}" data-track-index="7">{k} · shots {meta[k]["shots"]}{"" if src.exists() else " · RENDERING (slate)"}{(" · " + meta[k]["note"]) if meta[k].get("note") and meta[k]["note"].startswith("old") else ""}</div>\n'
        table.append((k, meta[k]['shots'], t, t + d, 'real' if src.exists() else 'placeholder'))
    ec = M.get('end_card')
    if ec:
        t = total; d = ec['dur']; total = round(total + d, 3)
        from . import endcard
        endcard.media(ctx, out); (out/'compositions'/'endcard.html').write_text(endcard.composition(ctx, ec, t, d, total))   # kit scene.endflight + kit fonts via the studio brand index (brand.json)
        host += (f'\n<div id="endcard-host" data-composition-id="endcard" data-composition-src="compositions/endcard.html" data-start="0" data-duration="{total}" data-track-index="14" '
                 f'data-width="{ctx.map["w"]}" data-height="{ctx.map["h"]}" style="position:absolute;left:0;top:0;width:{ctx.map["w"]}px;height:{ctx.map["h"]}px;z-index:3"></div>')
        table.append(('end', str(ec['shot']), t, t + d, 'coded'))
    for n, v in enumerate([] if final else M.get('vfx_todo', [])):   # remaining VFX layers (not built yet): small labels, one CSS flag turns them all off
        t = off[v['take']] + v['from']; d = round(v['to'] - v['from'], 3)
        body += f'<div id="todo{n}" class="clip vfxtodo" data-start="{t:.3f}" data-duration="{d:.3f}" data-track-index="9">{v["text"]}</div>\n'
        table.append(('todo ' + v['id'], v['text'].split('·')[1].strip(), t, t + d, 'to build'))
    if (ctx.dir/'captions.json').exists():   # subtitles: own sub-composition on its own track (never inside the hologram layer)
        (out/'compositions'/'captions.html').write_text(captions_composition(ctx, total, off)); (out/'fonts').mkdir(exist_ok=True)
        from . import brand; fnt = brand.resolve('font.instrumentserif-4'); shutil.copy(fnt, out/'fonts'/fnt.name)   # studio brand index font, not a template copy
        host += (f'\n<div id="captions-host" data-composition-id="captions" data-composition-src="compositions/captions.html" data-start="0" data-duration="{total}" data-track-index="10" '
                 f'data-width="{ctx.map["w"]}" data-height="{ctx.map["h"]}" style="position:absolute;left:0;top:0;width:{ctx.map["w"]}px;height:{ctx.map["h"]}px"></div>')
    cs_css = ''
    csf = ctx.dir/'cutscenes.json'
    if csf.exists():   # coded cutscenes: each its OWN sub-composition (+ for `behind` a foreground cut-out clip above it); toggle: html{--cutscenes:none}
        from . import cutscene
        for cid, c in core.jload(csf)['cutscenes'].items():
            t = off[c['take']] + c['take_start']; d = round(c['take_end'] - c['take_start'], 3)
            (out/'compositions'/f'cutscene-{cid}.html').write_text(cutscene.composition(cid, c, t, d, total))
            host += (f'\n<div id="cs-{cid}-host" class="csh" data-composition-id="cutscene-{cid}" data-composition-src="compositions/cutscene-{cid}.html" data-start="0" data-duration="{total}" data-track-index="{11 if c["mode"] == "replace" else 12}" '
                     f'data-width="{ctx.map["w"]}" data-height="{ctx.map["h"]}" style="position:absolute;left:0;top:0;width:{ctx.map["w"]}px;height:{ctx.map["h"]}px;z-index:2"></div>')
            if c['mode'] == 'behind':
                fg = f'fg_{c["matte"]["name"]}{"_hi" if final else ""}.webm'; src = ctx.dir/'media'/fg
                if not src.exists(): raise SystemExit(f'holo main: {fg} missing: run python3 -I tools/holo.py matte SLUG' + (' --hires' if final else ''))
                shutil.copy(src, out/'media'/fg)
                host += (f'\n<video id="fg-{cid}" class="clip csh" data-start="{t:.3f}" data-duration="{d:.3f}" data-media-start="0" data-track-index="13" src="media/{fg}" muted playsinline '
                         f'style="position:absolute;left:0;top:0;width:{ctx.map["w"]}px;height:{ctx.map["h"]}px;object-fit:fill;z-index:3"></video>')
                table.append(('cutscene', f'{cid} (behind, matte {c["matte"]["name"]})', t, t + d, 'coded'))
            else: table.append(('cutscene', f'{cid} (replaces {c["take"]} picture)', t, t + d, 'coded'))
        cs_css = '.csh{display:var(--cutscenes,block)}  /* html{--cutscenes:none} turns every cutscene (and its foreground cut-out) off */\n#hologram-host{z-index:4}#captions-host{z-index:5}\n'
    mj = out/'music.json'; note = ''
    if mj.exists():   # music bed: pre-ducked under the takes' speech, rendered to media/music.m4a (AAC 192k); editable from music.json, rebuilt on every main run
        from . import music; cfg = json.loads(mj.read_text()); info = music.build(cfg, out/'media', off, total, out)
        body += f'<audio id="music" data-start="0" data-duration="{total}" data-media-start="0" data-track-index="2" data-volume="1" src="media/music.m4a"></audio>\n'
        note = f"music: {pathlib.Path(cfg['file']).name} gain {info['gain_db_nominal']} dB nominal (duck -{cfg['duck_db']}, gaps +{cfg['gap_boost_db']}), fade in {cfg['fade_in']}s out {cfg['fade_out']}s, {info['speech_spans']} speech spans ({info['speech_s']}s), dialogue {info['dialogue_lufs']} LUFS / music raw {info['music_raw_lufs']} LUFS; pre-ducked media/music.m4a"
    css_main = (cs_css + "*{margin:0;padding:0;box-sizing:border-box} html,body{width:1080px;height:1920px;overflow:hidden;background:#0b0f14} #root{position:relative;width:1080px;height:1920px;overflow:hidden}\n"
                "html{--vfx-todo:" + ('none' if final else 'block') + ";--take-labels:" + ('none' if final else 'block') + ";--captions:block}  /* FLAGS: set --vfx-todo / --take-labels to none to hide the review labels; --captions:none turns the subtitles off */\n"
                ".slate{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 45%,#16393e 0%,#0d2427 60%,#081719 100%);display:flex;flex-direction:column;align-items:center;justify-content:center;gap:24px;font:500 46px Inter,system-ui,sans-serif;color:#f3efe6;text-align:center;padding:0 90px}\n"
                ".slate b{font-size:120px;font-weight:600;letter-spacing:-3px}.slate i{font-style:normal;font-size:34px;color:#ffd08a;font-family:ui-monospace,monospace}\n"
                ".slate.end .e1{font-size:64px;font-weight:600;letter-spacing:-1.5px}.slate.end .e2{font-size:54px;color:#ffb766}\n"
                ".tklab{display:var(--take-labels);position:absolute;left:36px;top:36px;font:600 26px ui-monospace,monospace;color:#ffd08a;background:#000a;padding:8px 14px;border-radius:10px;z-index:9}\n"
                ".vfxtodo{display:var(--vfx-todo);position:absolute;left:36px;top:96px;font:700 24px ui-monospace,monospace;color:#07090b;background:#9ad7ff;padding:8px 14px;border-radius:8px;z-index:9}\n")
    html = (f'<!DOCTYPE html>\n<html lang="en" data-resolution="portrait"><head><meta charset="UTF-8"><meta name="viewport" content="width=1080, height=1920">\n{GSAP}\n'
            f'<style>{css_main}</style></head><body>\n'
            f'<div id="root" data-composition-id="main" data-start="0" data-duration="{total}" data-fps="{ctx.map["fps"]}" data-width="{ctx.map["w"]}" data-height="{ctx.map["h"]}">\n{body}{host}\n</div>\n'
            f'<script>\nconst tl=gsap.timeline({{paused:true}}); tl.to({{}},{{duration:{total}}});\n'
            +
            f'window.__timelines=window.__timelines||{{}}; window.__timelines["main"]=tl;\n</script></body></html>\n')
    (out/'timeline.txt').write_text(note + '\n' * bool(note) + '\n'.join(f'{a:<10}{b:<22}{c:8.2f} - {dd:8.2f}  {e}' for a, b, c, dd, e in table) + '\n')
    (out/'index.html').write_text(html); return out, total

def lab(slug, lab_dir='hf_hologram'):
    """the hologram LAB: Part 1 = the real pane shots as playing video back to back (lab clock), Part 2 = scenes H1-H6 on still plates"""
    ctx = Ctx(slug, lab_dir); copy_layer_media(ctx, ctx.dir/'media'); m = ctx.map; fm = lambda t: f'{int(t//60)}:{t%60:04.1f}'; body = ''; t = 0.0; L = {}
    chip = lambda cid, text, s0, d0: f'<div id="{cid}" class="clip lab" data-start="{s0:.3f}" data-duration="{d0:.3f}" data-track-index="8">{text} <b>{fm(s0)}-{fm(s0+d0)}</b></div>\n'
    for k, s in m['shots'].items():
        d = round(s['take_end']-s['take_start'], 3); L[k] = t; tk = s['take']
        body += (f'<video id="v{k}" class="clip fill" data-start="{t:.3f}" data-duration="{d:.3f}" data-media-start="{s["take_start"]:.3f}" data-track-index="0" src="media/{tk}.mp4" muted playsinline></video>\n'
                 f'<audio id="a{k}" data-start="{t:.3f}" data-duration="{d:.3f}" data-media-start="{s["take_start"]:.3f}" data-track-index="3" src="media/{tk}.m4a"></audio>\n') + chip(f'chip{k}', s['label'], t, d)
        t += d
    O = round(t, 3); html1, js1 = panes_and_js(ctx, lambda k: L[k]); body += html1
    def H(shot, tt, dx=0):
        r = min(ctx.track[shot], key=lambda x: abs(x['t'] - tt))['H'][:8]; r = list(r); r[2] += dx; return r
    led, cab = m['lab']['ledger'], m['lab']['cabinet']; H_LEDGER = H(led['shot'], led['t'], led.get('dx', 0)); H_CAB = H(cab['shot'], cab['t']); H_FLAT = [1.4, 0, 92, 0, 1.4, 600, 0, 0]
    SC = [('H1', 'Rise from the glass · still plate', 0.0, 5.0), ('H2', 'Hover · still plate', 5.0, 3.0), ('H3', 'Chart drawn · still plate', 8.0, 5.0),
          ('H4', 'Morph in place: results, then search · still plate', 13.0, 6.0), ('H5', 'Tilt on the cabinet · still plate', 19.0, 4.0), ('H6', 'Clean, face-on', 23.0, 4.0)]
    TOT = O + 27.0
    body += (f'<img id="plA" class="clip fill" data-start="{O:.3f}" data-duration="19.0" data-track-index="0" src="media/{led["plate"]}">\n'
             f'<img id="plB" class="clip fill" data-start="{O+19:.3f}" data-duration="4.0" data-track-index="0" src="media/{cab["plate"]}">\n'
             f'<div id="plC" class="clip fill bgteal" data-start="{O+23:.3f}" data-duration="4.0" data-track-index="0"></div>\n')
    for n, nm, s0, d0 in SC: body += chip(f'chip{n}', f'{n} · {nm}', O+s0, d0)
    def lab_pane(pid, Hm, s0, d0, init, geo): return core.pane(pid, Hm, s0, d0, core.f_pane(pid+'_f', init, ctx.layers, ctx.curves), ctx.st, geo)
    body += lab_pane('pA', H_LEDGER, O, 19.0, 'A', m['shots'][led['shot']]['geo']) + lab_pane('pB', H_CAB, O+19, 4.0, 'C', m['shots'][cab['shot']]['geo']) + lab_pane('pC', H_FLAT, O+23, 4.0, 'A', m['shots'][cab['shot']]['geo'])
    js = f"const tl=gsap.timeline({{paused:true}}); tl.to({{}},{{duration:{TOT}}});\n{core.runtime_js(ctx.st, ctx.arc)}\n{js1}\n"
    js += (f"rise('pA',{O+.35:.3f},1.7,null,{O+19:.3f}); gsap.set('#pA .l1,#pA .l2',{{strokeDashoffset:1}}); gsap.set('#pA .dot',{{opacity:0}});\n"
           f"floatY('pA',{O+2.4:.3f},{O+19:.3f}); drawLine('pA',1,{O+8.5:.3f},1.35); drawLine('pA',2,{O+9.9:.3f},1.5);\n"
           f"gsap.set('#pA .tag',{{opacity:0}}); tl.to('#pA .t1',{{opacity:1,duration:.3}},{O+9.8:.3f}).to('#pA .t2',{{opacity:1,duration:.3}},{O+11.4:.3f}); fadeLight('pA',{O+2.6:.3f});\n"
           f"leanAB('pA',{O+14.0:.3f}); leanBC('pA',{O+16.8:.3f}); openNow('pB'); floatY('pB',{O+19.4:.3f},{O+23:.3f});\n"
           f"gsap.set('#pC_pi',{{opacity:.92}}); gsap.set('#pC .spill',{{opacity:1}}); leanAB('pC',{O+25.0:.3f});\n"
           f"breathe('pA',{O:.3f},{O+19:.3f}); breathe('pB',{O+19:.3f},{O+23:.3f}); breathe('pC',{O+23:.3f},{O+27:.3f});\n"
           "window.__timelines=window.__timelines||{}; window.__timelines[\"main\"]=tl;\n")
    lab_css = (".fill{position:absolute;inset:0;width:1080px;height:1920px;object-fit:cover}\n.bgteal{background:radial-gradient(ellipse at 50% 45%,#16393e 0%,#0d2427 60%,#081719 100%)}\n"
               ".lab{position:absolute;left:36px;top:36px;font:600 28px ui-monospace,monospace;color:#ffd08a;background:#000a;padding:10px 16px;border-radius:10px;z-index:9} .lab b{font-weight:500;font-size:21px;color:#fff6e6aa;margin-left:12px}\n"
               "*{margin:0;padding:0;box-sizing:border-box} html,body{width:1080px;height:1920px;overflow:hidden;background:#0b0f14} #root{position:relative;width:1080px;height:1920px;overflow:hidden;font-family:Inter,system-ui,sans-serif;color:#f3efe6}\n")
    page = (f'<!DOCTYPE html>\n<html lang="en" data-resolution="portrait"><head><meta charset="UTF-8"><meta name="viewport" content="width=1080, height=1920">\n{GSAP}\n<style>{lab_css}{core.css(ctx.st, core.shot_css(m, m["shots"]))}</style></head><body>\n'
            f'<div id="root" data-composition-id="main" data-start="0" data-duration="{TOT}" data-fps="{m["fps"]}" data-width="{m["w"]}" data-height="{m["h"]}">\n{body}</div>\n<script>{js}</script></body></html>')
    (ctx.dir/'index.html').write_text(page); return ctx.dir/'index.html', TOT
