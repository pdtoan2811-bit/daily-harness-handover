#!/usr/bin/env python3
"""hf_subcomp.py - move a built cut's coded inserts and its captions into two sub-compositions (Studio lint clean).

  python3 -I tools/hf_subcomp.py SLUG [--dir hf]

Why (owner 2026-12-07, Studio lint on a real cut): Studio grades `nested_structure_needs_subcomposition` as an ERROR
(each coded insert is nested markup on the root timeline) and warns `timeline_track_too_dense` (21 captions on one track).
Every insert element goes, unchanged, into compositions/inserts.html and every caption into compositions/captions.html.
Both start at 0 and span the film, so every element keeps its data-start and every tween keeps its time: the sub-timeline
is nested at its host's start (0). Their script lines move with them. GSAP is NOT re-loaded in the sub files (the loader
does not dedupe external scripts; a second gsap would replace window.gsap under the main timeline). Asset paths stay
root-relative ("media/..."): compositions are served with the project root as their base URL.
Also neutralises the design kit's unused `z-index: -1` (.k-place focal glow) in the project's copy of kit-core.css.
Run it LAST: autocut -> capfix -> hf_subcomp (autocut calls both when edit/capfix_<dir>.json exists)."""
import os, re, sys

slug = sys.argv[1]
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "projects", slug)
OUT = os.path.join(P, "edit", sys.argv[sys.argv.index("--dir") + 1] if "--dir" in sys.argv else "hf")
p = os.path.join(OUT, "index.html"); h = open(p).read()
if all(f'data-composition-id="{g}"' in h and 'data-composition-src="compositions/' + g in h for g in ("inserts", "captions", "placeholders")): sys.exit("hf_subcomp: already split (rebuild with autocut first)")
# placeholders (2026-12-11, Studio lint on a storyboard-placeholder project): the storyboard board panels for shots with no take yet and the
# end-card placeholder are nested markup on the root timeline (ERROR) and one of them has no id (warning): give it an id, split them out.
_k = [0]
def _id(m): _k[0] += 1; return f'<div id="real-{_k[0]}"{m.group(1)}'
h = re.sub(r'<div((?![^>]*\bid=)[^>]*class="(?:clip )?real\b)', _id, h)


def element_at(src, i):
    """(start, end) of the balanced <div ...> ... </div> opening at i"""
    depth, k = 0, i
    for m in re.finditer(r"<(/?)div\b[^>]*>", src[i:]):
        depth += -1 if m.group(1) else 1
        if depth == 0: return i, i + m.end()
    raise ValueError(f"unbalanced div at {i}")


root = re.search(r'<div[^>]*data-composition-id="main"[^>]*data-duration="([0-9.]+)"[^>]*>', h)
TOTAL = float(root.group(1)); W = re.search(r'data-width="(\d+)"', root.group(0)).group(1); H = re.search(r'data-height="(\d+)"', root.group(0)).group(1)
s_open = h.rindex("<script>"); s_close = h.index("</script>", s_open)
js_lines = h[s_open + len("<script>"):s_close].split("\n")

groups = {"inserts": (r'<div id="(ins\d+)" class="lli\b', r"#?ins\d+(?!\d)", 1),
          "captions": (r'<div id="(cap\d+)" class="clip cap\b', r"#cap\d+(?!\d)", 2),
          "placeholders": (r'<div\b(?=[^>]*\bid="((?:b|real-)\d+)")(?=[^>]*class="(?:clip )?(?:board|real)\b)', r"#?(?:b|real-)\d+(?!\d)", 3)}
for gid, (el_re, js_re, track) in groups.items():
    if f'data-composition-src="compositions/{gid}.html"' in h: continue
    spans = [element_at(h, m.start()) for m in re.finditer(el_re, h)]
    if not spans: continue
    ids = [re.match(el_re, h[a:b]).group(1) for a, b in spans]
    parts = [h[a:b] for a, b in spans]
    if gid in ("inserts", "placeholders"):   # lint caps a track at 3 timed elements; inserts never overlap in time, so each takes its own track
        parts = [re.sub(r'data-track-index="\d+"', f'data-track-index="{k + 1}"', x, count=1) for k, x in enumerate(parts)]
    else:                  # a caption-cue class exempts subtitles from the density cap (lint CAPTION_CUE_TOKEN)
        parts = [x.replace('class="clip cap', 'class="clip cap subtitle-line', 1) for x in parts]
    body = "\n".join(parts)
    mine = [l for l in js_lines if any(re.search(rf'(?<![\w-]){re.escape(i)}(?!\d)', l) for i in ids)]
    clash = [l[:80] for l in mine if re.search(r"#cap\d", l) and gid == "inserts" or re.search(r"ins\d", l) and gid == "captions"]
    if clash: sys.exit(f"hf_subcomp: a script line touches both groups: {clash[:2]}")
    js_lines = [l for l in js_lines if l not in mine]
    os.makedirs(os.path.join(OUT, "compositions"), exist_ok=True)
    box = f"position:absolute;left:0;top:0;width:{W}px;height:{H}px"
    open(os.path.join(OUT, "compositions", f"{gid}.html"), "w").write(
        f'<template id="{gid}-template">\n'
        f'<div id="{gid}-root" data-composition-id="{gid}" data-width="{W}" data-height="{H}" data-duration="{TOTAL}" style="{box}">\n'
        f'{body}\n</div>\n<script>\n(function(){{\nvar tl = gsap.timeline({{ paused: true }});\n' + "\n".join(mine) +
        f'\ntl.to({{}}, {{ duration: {TOTAL} }}, 0);\nwindow.__timelines = window.__timelines || {{}}; window.__timelines["{gid}"] = tl;\n}})();\n</script>\n</template>\n')
    host = (f'<div id="{gid}-host" data-composition-id="{gid}" data-composition-src="compositions/{gid}.html" data-start="0" '
            f'data-duration="{TOTAL}" data-track-index="{track}"{' data-track-kind="captions"' if gid == "captions" else ""} data-width="{W}" data-height="{H}" style="{box}"></div>')
    for k, (a, b) in enumerate(sorted(spans, reverse=True)):   # cut from the end so earlier offsets hold; the host takes the first slot
        h = h[:a] + (host if (a, b) == spans[0] else "") + h[b:]
    s_open = h.rindex("<script>"); s_close = h.index("</script>", s_open)
    h = h[:s_open + len("<script>")] + "\n".join(js_lines) + h[s_close:]
    print(f"{gid}: {len(ids)} elements, {len(mine)} script lines -> compositions/{gid}.html")
open(p, "w").write(re.sub(r"\n{3,}", "\n\n", h))

kc = os.path.join(OUT, "kit-core.css")
if os.path.exists(kc):
    c = open(kc).read()
    c2 = re.sub(r'(\.k-place\[data-focal="on"\]::before\{[^}]*?)z-index:\s*-1', r"\1z-index: 0", c)
    if c2 != c:
        c2 += '\n.k-place[data-focal="on"]{isolation:isolate}.k-place[data-focal="on"]>*{position:relative;z-index:1}\n'
        open(kc, "w").write(c2); print("kit-core.css: focal glow z-index -1 -> 0 inside an isolated .k-place")
