#!/usr/bin/env python3
"""capfix.py - set caption times in a built cut from a JSON of {text-prefix: [start, end]} (times from the cut's own audio).

  python3 -I tools/capfix.py SLUG --dir hf_mira_v2 --fix edit/capfix_mira_v2.json

Why (2026-12-07, The Bridge v2): autocut's onset snap and take-check placed 9 captions 0.6-1.8 s off; a one-word line
("Hottest?") matched another speaker's line. Re-run after every autocut rebuild (autocut rewrites index.html)."""
import json, os, re, sys
slug = sys.argv[1]; P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "projects", slug)
D = os.path.join(P, "edit", sys.argv[sys.argv.index("--dir") + 1]); fix = json.load(open(os.path.join(P, sys.argv[sys.argv.index("--fix") + 1])))
p = os.path.join(D, "index.html"); h = open(p).read()
caps = re.findall(r'<div id="(cap\d+)" class="clip cap[^"]*" data-start="([0-9.-]+)" data-duration="([0-9.]+)"[^>]*>(.*?)</div>', h)
for pre, (a, b) in fix.items():
    hit = [c for c in caps if re.sub(r"<[^>]+>|\*", "", c[3]).strip().startswith(pre)]
    if len(hit) != 1: sys.exit(f"capfix: '{pre}' matched {len(hit)} captions")
    cid, a0, d0, _ = hit[0]; a0, d0 = float(a0), float(d0); b = b if b is not None else a0 + d0
    h = re.sub(rf'(<div id="{cid}" class="clip cap[^"]*" )data-start="[0-9.-]+" data-duration="[0-9.]+"', rf'\1data-start="{a:.3f}" data-duration="{b - a:.3f}"', h)
    def mv(m):   # entrance tweens move with the start; the fade-out sits 0.27 s before the new end
        t = float(m.group(2)); fade = "opacity:0,duration:" in m.group(1) and ".w" not in m.group(1)
        return f'{m.group(1)}{(b - .27) if fade else (t + a - a0):.3f});'
    h = re.sub(rf'(tl\.(?:fromTo|to)\("#{cid}(?: [^"]*)?"[^\n]*?\}},)(-?[0-9.]+)\);', mv, h)
    print(f"{cid} {pre[:28]:28} {a0:6.2f}-{a0 + d0:6.2f} -> {a:6.2f}-{b:6.2f}")
open(p, "w").write(h)
