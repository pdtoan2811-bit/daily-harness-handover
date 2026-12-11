#!/usr/bin/env python3 -I
"""shotplan: turn a scene type + duration into a timed shot plan (camera size/angle/lens/move/DOF + prompt phrase), from research/camera-grammar/grammar.json.
  python3 -I tools/shotplan.py --list                                      # scene types + templates
  python3 -I tools/shotplan.py --type horror --duration 30 --brief [--fit]  # compact ~120-token plan; --fit splits long holds and gives locked shots a slow move until the checks pass
  python3 -I tools/shotplan.py --card OTS | --find tense lonely            # one ~100-token card / best 8 matches
  checks = shotcheck's rules: avg shot <=2.5 s, none >4 s, <=25% locked/still shots (no still shots, owner, 2026-12-04)
  python3 -I tools/shotplan.py --type horror --duration 30                 # cut plan, checked against the daily rule (avg <=2.5 s, none >4 s)
  python3 -I tools/shotplan.py --type duel --duration 45 --mode oner       # ONE camera path, clip joins marked (--clip 15)
  python3 -I tools/shotplan.py --type chase --duration 20 --mode hybrid    # holds stay one shot, the rest cuts
  python3 -I tools/shotplan.py --template pas --duration 30               # whole-video structure (pas, aida, bab, trailer, rule_of_three, micro_story ... see --list)
  python3 -I tools/shotplan.py --check '0-3,3-5,5-7.5,...'                 # verify a hand-merged shot list against the daily rule
  python3 -I tools/shotplan.py --md-recipes                                # the recipe tables for CAMERA-GRAMMAR.md
  add --json for machine output. Numbers are starting points (evidence: sourced|mixed|inferred): test them on a real cut."""
import argparse, json, math, pathlib, sys
G = json.loads((pathlib.Path(__file__).resolve().parent.parent / "research/camera-grammar/grammar.json").read_text())
P, CUT = G["phrases"], G["cut_len_s"]
LADDER = ["EWS", "WS", "MS", "MCU", "CU", "ECU"]
AVG_MAX, SHOT_MAX, STILL_MAX = 2.5, 4.0, 0.25   # tools/shotcheck.py: avg shot <=2.5 s, none >4 s, <=25% locked/still shots (owner, 2026-12-04: no still shots)       # tools/shotcheck.py limits for the daily; never relax

def phrase(size, angle, lens, move, dof):
    a = P["angle"].get(angle, angle); mv = P["move"].get(move, move); d = P["dof"].get(dof, dof)
    return f"{P['size'].get(size, size)}, {a}, {lens}mm lens, {mv}, {d}"

def vary(size, move, i):
    """shot i of a beat that is split into several: a push-in tightens a rung each shot; anything else alternates tighter / wider so the cuts change size (no two neighbours alike)."""
    if size not in LADDER or i == 0: return size
    off = i if move == "push" else [0, 1, -1, 2, -2, 3][min(i, 5)]
    return LADDER[min(len(LADDER) - 1, max(0, LADDER.index(size) + off))]

def still_info(rows):
    st = [x for x in rows if x.get("move") == "locked"]; return len(st), len(rows)

def unstill(rows):
    """turn the longest locked shots into motivated slow moves (close = push, wide = drift) until locked share <= 25%; shotcheck's rule."""
    while True:
        n, tot = still_info(rows)
        if tot == 0 or n / tot <= STILL_MAX: return
        x = max((r for r in rows if r["move"] == "locked"), key=lambda r: r["t1"] - r["t0"])
        x["move"] = "push" if x["size"] in ("MS", "MCU", "CU", "ECU", "INSERT") else "drift"; x["added_motion"] = True
        x["prompt"] = phrase(x["size"], x["angle"], x["lens"], x["move"], x["dof"])

def plan(typ, dur, mode, clip):
    r = G["recipes"][typ]; t = 0.0; rows = []
    for name, pct, size, angle, lens, move, dof, cut in r["beats"]:
        bd = dur * pct / 100
        if mode == "oner": n = 1
        elif mode == "hybrid": n = 1 if cut == "hold" else max(1, round(bd / CUT[cut]))
        else: n = max(1, math.ceil(bd / CUT["hold"])) if cut == "hold" else max(1, round(bd / CUT[cut]))
        for i in range(n):
            sl = bd / n; sz = vary(size, move, i)
            rows.append(dict(t0=round(t, 2), t1=round(t + sl, 2), beat=name, cut=cut, size=sz, angle=angle, lens=lens, move=move, dof=dof, prompt=phrase(sz, angle, lens, move, dof)))
            t += sl
    out = dict(clip=clip, type=typ, label=r["label"], evidence=r["evidence"], duration=dur, mode=mode, shots=rows, long_take=r["long_take"], mistakes=r["mistakes"], example=r["example"])
    lens_ = [x["t1"] - x["t0"] for x in rows]
    if mode == "oner":
        joins = [round(clip * k, 1) for k in range(1, int(dur // clip) + (0 if dur % clip == 0 else 0)) if clip * k < dur]
        out["joins"] = [dict(t=j, inside=next(x["beat"] for x in rows if x["t0"] <= j < x["t1"]), advice="hide the join in a passing object / doorway / dark crossing with motion already at speed; generate 1-2 s extra, seed from a frame before the slow-down, re-inject refs") for j in joins]
        unstill(rows)
        mv = sum(1 for x in rows if x.get("added_motion"))
        out["check"] = "oner: one camera path (avg/max shot limits do not apply); " + (f"{mv} locked segment(s) given a slow move (25% still rule); " if mv else "") + ("fits ONE clip, no join needed; " if dur <= clip else "") + "each clip carries one beat; keep a standalone backup cut of each big beat"
    else:
        avg = sum(lens_) / len(lens_); mx = max(lens_)
        sn, stot = still_info(rows); still_bad = stot and sn / stot > STILL_MAX
        out["check"] = dict(shots=len(rows), avg_s=round(avg, 2), max_s=round(mx, 2), still=f"{sn}/{stot}", avg_ok=avg <= AVG_MAX, max_ok=mx <= SHOT_MAX,
                            verdict="PASS" if avg <= AVG_MAX and mx <= SHOT_MAX and not still_bad else "FLAG: " + ("avg>%.1f " % AVG_MAX if avg > AVG_MAX else "") + ("a shot >%.0f s (a deliberate hold: note it in the brief) " % SHOT_MAX if mx > SHOT_MAX else "") + (f"{sn} of {stot} shots are locked/still (max 25%, shotcheck rule) " if still_bad else "") + "- fix the brief (more beats, shorter holds, motion on stills), never relax the limit")
    return out

def plan_template(key, dur, mode):
    """whole-video structure template -> timed segments + shot counts (no camera words: pick a scene recipe per segment)."""
    T = G["templates"][key]; t = 0.0; rows = []
    for name, pct, en, cc in T["segments"]:
        cut = G["cut_classes"][cc]; bd = dur * pct / 100
        n = 1 if mode == "hybrid" and cut == "hold" else (max(1, math.ceil(bd / CUT["hold"])) if cut == "hold" else max(1, round(bd / CUT[cut])))
        for i in range(n):
            sl = bd / n; rows.append(dict(t0=round(t, 2), t1=round(t + sl, 2), beat=name, cut=cut, size="", energy=en)); t += sl
    ls = [x["t1"] - x["t0"] for x in rows]; avg, mx = sum(ls) / len(ls), max(ls)
    return dict(template=key, label=T["label"], evidence=T["evidence"], duration=dur, mode=mode, shots=rows, best_for=T["best_for"], scaling=T["scaling"], mistakes=T["mistakes"], example=T["example"], source=T["source"],
                check=dict(shots=len(rows), avg_s=round(avg, 2), max_s=round(mx, 2), verdict="PASS" if avg <= AVG_MAX and mx <= SHOT_MAX else "FLAG: avg>%.1f or a shot >%.0f s - fix the brief, never relax the limit" % (AVG_MAX, SHOT_MAX)))

def fit(o):
    """split the longest shot (size steps tighter/wider) until the daily limits pass; the limits themselves are never relaxed."""
    rows = o["shots"]
    while True:
        ls = [x["t1"] - x["t0"] for x in rows]
        if sum(ls) / len(ls) <= AVG_MAX - 0.05 and max(ls) <= SHOT_MAX - 0.3: break
        i = ls.index(max(ls)); x = rows[i]; mid = round((x["t0"] + x["t1"]) / 2, 2)
        y = dict(x, t0=mid); x["t1"] = mid
        if "lens" in x:
            y["size"] = vary(x["size"], x["move"], 1); y["prompt"] = phrase(y["size"], y["angle"], y["lens"], y["move"], y["dof"])
        rows.insert(i + 1, y)
    unstill(rows); ls = [x["t1"] - x["t0"] for x in rows]; sn, stot = still_info(rows); ch = sum(1 for x in rows if x.get("added_motion"))
    o["check"] = dict(shots=len(rows), avg_s=round(sum(ls) / len(ls), 2), max_s=round(max(ls), 2), still=f"{sn}/{stot}", avg_ok=True, max_ok=True, verdict="PASS (fitted: long holds split into more shots" + (f"; {ch} locked shot(s) given a slow motion to meet the 25% still rule" if ch else "") + ")")
    return o

def check_times(spec):
    """verify a hand-built shot list: durations '3,2,2.5' or ranges '0-3,3-5,5-7.5'."""
    ls = []
    for part in spec.replace(" ", "").split(","):
        if "-" in part: a, b = part.split("-"); ls.append(float(b) - float(a))
        elif part: ls.append(float(part))
    avg, mx = sum(ls) / len(ls), max(ls); long_ = [round(x, 2) for x in ls if x > SHOT_MAX]
    v = "PASS" if avg <= AVG_MAX and mx <= SHOT_MAX else "FLAG: " + ("avg>%.1f " % AVG_MAX if avg > AVG_MAX else "") + (f"shots over {SHOT_MAX:g}s: {long_} " if long_ else "") + "- split the longest shots or cut more; never relax the limit"
    print(f"{len(ls)} shots, total {sum(ls):.1f}s, avg {avg:.2f}s, max {mx:.2f}s -> {v}")

REVEAL = dict(pas="Solution", aida="Interest", bab="After", ugc="Discovery / product", demo="Feature hook", tiktok_native="Hook with value proposition", hook_story_offer="Hook", reverse="Payoff flash", product_reveal="Teaser flash", problem_solution="Mechanism in 2-3 steps")

def show_template(o):
    print(f"# {o['label']} - {o['duration']} s, {o['mode']} (evidence: {o['evidence']}); best for {o['best_for']}")
    seg = {}
    for x in o["shots"]: d = seg.setdefault(x["beat"], [x["t0"], x["t1"], 0, x["energy"], x["cut"]]); d[1] = x["t1"]; d[2] += 1
    print("| time | segment | energy | cut | shots |\n|---|---|---|---|---|")
    for k, v in seg.items(): print(f"| {v[0]:.1f}-{v[1]:.1f} | {k} | {v[3]} | {v[4]} | {v[2]} |")
    c = o["check"]; print(f"CHECK: {c['shots']} shots, avg {c['avg_s']} s, max {c['max_s']} s -> {c['verdict']}")
    print(f"SCALING: {o['scaling']}\nMISTAKES: {o['mistakes']}\nEXAMPLE: {o['example']}\nSOURCE: {o['source']}\nPair each segment with a scene recipe (--list) for the camera words.")

def md_templates():
    print("| Template | Best for | Segments (% , energy, cut) | Scaling | Mistakes | Evidence |\n|---|---|---|---|---|---|")
    for k, t in G["templates"].items():
        print(f"| `{k}` {t['label']} | {t['best_for']} | " + "; ".join(f"{a} {b}% {c} {d}" for a, b, c, d in t["segments"]) + f" | {t['scaling']} | {t['mistakes']} | {t['evidence']} |")

def show(o):
    print(f"# {o['label']} - {o['duration']} s, {o['mode']} (evidence: {o['evidence']})")
    print("| time | beat | camera | prompt phrase |\n|---|---|---|---|")
    for x in o["shots"]:
        print(f"| {x['t0']}-{x['t1']} | {x['beat']} | {x['size']} {x['angle']} {x['lens']}mm {x['move']} {x['dof']} | {x['prompt']} |")
    if o["mode"] == "oner":
        for j in o["joins"]: print(f"JOIN at {j['t']} s inside '{j['inside']}': {j['advice']}")
        print("CHECK:", o["check"])
    else:
        c = o["check"]; print(f"CHECK: {c['shots']} shots, avg {c['avg_s']} s, max {c['max_s']} s, still {c.get('still', '-')} -> {c['verdict']}")
    print(f"LONG TAKE: {o['long_take']}\nMISTAKES: {o['mistakes']}\nEXAMPLE: {o['example']}")


TEMPLATE_RECIPES = dict(product_reveal="product", demo="product", jumpscare="horror", rule_of_three="comedy", sitcom_gag="comedy", montage="montage", trailer="reveal", micro_story="emotional", reverse="reveal", travel_ladder="montage", music_video="montage", curiosity_loop="direct_address", problem_solution="direct_address", ugc="direct_address", cold_open_loop="horror")
DEFAULT_CAM = {("short", "H"): "CU/INSERT inserts, vary the size every shot, 35-50mm, handheld or push, deep focus", ("mid", "M"): "MS/MCU, 50mm, locked or slow push, shallow", ("mid", "H"): "MS/MCU, 35-50mm, track or push, vary sizes",
               ("hold", "L"): "WS or slow CU, 35-85mm, locked or drift, one held shot", ("hold", "M"): "MS or WS, 50mm, locked, one held shot", ("hold", "H"): "WS, 24-35mm, crane or locked, one held image"}

def brief(o):
    """compact, directive, self-contained (~25 tokens per beat): what a mid-size model needs, nothing it must re-derive."""
    seg = {}
    for x in o["shots"]: d = seg.setdefault(x["beat"], dict(t0=x["t0"], t1=x["t1"], n=0, first=x, last=x)); d["t1"] = x["t1"]; d["n"] += 1; d["last"] = x
    c = o["check"]; out = [f"{o['label']} | {o['duration']:g}s {o['mode']} | evidence {o['evidence'].split(' ')[0]}"]
    for name, d in seg.items():
        f, l = d["first"], d["last"]
        if "lens" in f:
            sz = f["size"] if f["size"] == l["size"] else f["size"] + ">" + l["size"]
            out.append(f"{d['t0']:g}-{d['t1']:g} {name}: {d['n']} shot{'s' if d['n'] > 1 else ''}{' @' + format((d['t1'] - d['t0']) / d['n'], '.1f') + 's' if d['n'] > 1 else ''}, {sz}, {f['angle']}, {f['lens']}mm, {f['move']}, {f['dof']}; {f['cut']}")
        else: out.append(f"{d['t0']:g}-{d['t1']:g} {name}: {d['n']} shot{'s' if d['n'] > 1 else ''}{' @' + format((d['t1'] - d['t0']) / d['n'], '.1f') + 's' if d['n'] > 1 else ''}, energy {f['energy']}, {f['cut']}; camera: " + DEFAULT_CAM.get((f["cut"], f["energy"]), DEFAULT_CAM.get((f["cut"], "M"), "MS, 50mm, locked")))
    if o["mode"] == "oner" and not o["joins"]: out.append(f"joins: none ({o['duration']:g}s fits one {o.get('clip', 15):g}s clip)")
    elif o["mode"] == "oner":
        out.append("joins: " + ", ".join(f"{j['t']:g}s in '{j['inside']}'" for j in o["joins"]) + " (hide in a passing object / dark crossing; seed before the slow-down)")
    else: out.append(f"check: {c['verdict'].split(' - ')[0]} (avg {c['avg_s']}s, max {c['max_s']}s" + (f", still {c['still']}" if c.get("still") else "") + ")" + ("  -> rerun with --fit to split long holds until it passes" if c["verdict"].startswith("FLAG") else ""))
    if o.get("template") in REVEAL:
        first = next(x for x in o["shots"] if x["beat"] == REVEAL[o["template"]]); out.append(f"the product/answer first appears at {first['t0']:g}s ({first['t0'] / o['duration'] * 100:.0f}% in, segment '{REVEAL[o['template']]}'): if your hero must show earlier, pick another template or move it into the hook")
    if "template" in o: out.append("timings here rule; for exact camera words per segment run --type " + TEMPLATE_RECIPES.get(o["template"], "<scene type>") + " --brief and reuse its beat specs (its timings do not apply)")
    if any(x.get("move") == "push" for x in o["shots"]) and any(d["n"] > 1 and d["first"].get("move") == "push" for d in seg.values()): out.append("note: in a split push beat each shot starts tighter than the last (the push continues across the cuts)")
    if o["mode"] == "oner": out.insert(1, f"clips: {math.ceil(o['duration'] / o.get('clip', 15))} x {o.get('clip', 15):g}s (generate each ~2 s long, trim the slow tail)")
    out.append("avoid: " + o["mistakes"])
    return "\n".join(out)

def card(key):
    k = key.strip()
    if k in G["recipes"]:
        r = G["recipes"][k]; return f"{r['label']} [{r['evidence']}] shots {r['shot_len'][0]}-{r['shot_len'][1]}s\nbeats: " + "; ".join(f"{b[0]} {b[1]}% {b[2]}/{b[3]}/{b[4]}mm/{b[5]}/{b[7]}" for b in r["beats"]) + f"\nlong take: {r['long_take']}\navoid: {r['mistakes']}\nexample: {r['example']}"
    if k in G["templates"]:
        t = G["templates"][k]; return f"{t['label']} [{t['evidence']}] for {t['best_for']}\nsegments: " + "; ".join(f"{a} {b}% {c} {d}" for a, b, c, d in t["segments"]) + f"\nscaling: {t['scaling']}\navoid: {t['mistakes']}"
    if k in G["intents"]: return f"{k}: {G['intents'][k]}"
    if k in G["terms"]: return f"{k}: {G['terms'][k]}"
    sys.exit("no card; try --find")

def find(words):
    ws = [w.lower() for w in " ".join(words).replace(",", " ").split() if len(w) > 2]; hits = []
    def add(kind, key, text):
        sc = sum(w in (key + " " + text).lower() for w in ws)
        if sc: hits.append((sc, kind, key, text))
    for k, r in G["recipes"].items(): add("scene", k, r["label"] + " " + " ".join(b[0] for b in r["beats"]) + " " + r["example"])
    for k, t in G["templates"].items(): add("template", k, t["label"] + " " + t["best_for"])
    for k, v in G["intents"].items(): add("intent", k, v)
    for k, v in G["terms"].items(): add("term", k, v)
    hits.sort(key=lambda h: -h[0])
    for sc, kind, key, text in hits[:8]: print(f"{kind:8} {key:16} {text[:150]}")
    if not hits: print("no match; try --list")

def md_recipes():
    for k, r in G["recipes"].items():
        print(f"### {r['label']} (`{k}`, evidence: {r['evidence']})")
        print("| Beat | % | Size | Angle | Lens | Move | DOF | Cut |\n|---|---|---|---|---|---|---|---|")
        for b in r["beats"]: print("| " + " | ".join(str(v) for v in b) + " |")
        print(f"\nShot length {r['shot_len'][0]}-{r['shot_len'][1]} s. Long take: {r['long_take']} Example: {r['example']}. Mistakes: {r['mistakes']}.\n")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--list", action="store_true"); ap.add_argument("--md-recipes", action="store_true")
    ap.add_argument("--type"); ap.add_argument("--brief", action="store_true"); ap.add_argument("--check"); ap.add_argument("--fit", action="store_true"); ap.add_argument("--card"); ap.add_argument("--find", nargs="+"); ap.add_argument("--template"); ap.add_argument("--md-templates", action="store_true"); ap.add_argument("--duration", type=float, default=30); ap.add_argument("--mode", default="cut", choices=["cut", "oner", "hybrid"])
    ap.add_argument("--clip", type=float, default=15); ap.add_argument("--json", action="store_true"); a = ap.parse_args()
    if a.list:
        for k, r in G["recipes"].items(): print(f"scene     {k:16} {r['evidence']:9} {r['label']}")
        for k, r in G["templates"].items(): print(f"template  {k:16} {r['best_for']}: {r['label']}")
    elif a.check: check_times(a.check)
    elif a.card: print(card(a.card))
    elif a.find: find(a.find)
    elif a.md_recipes: md_recipes()
    elif a.md_templates: md_templates()
    elif a.template:
        if a.template not in G["templates"]: sys.exit("unknown template: " + ", ".join(G["templates"]))
        o = plan_template(a.template, a.duration, "hybrid" if a.mode == "hybrid" else "cut"); o = fit(o) if a.fit else o; print(json.dumps(o, indent=1)) if a.json else (print(brief(o)) if a.brief else show_template(o))
    elif a.type:
        if a.type not in G["recipes"]: sys.exit("unknown type; --list")
        o = plan(a.type, a.duration, a.mode, a.clip); o = fit(o) if a.fit and a.mode != "oner" else o; print(json.dumps(o, indent=1)) if a.json else (print(brief(o)) if a.brief else show(o))
    else: ap.print_help()
