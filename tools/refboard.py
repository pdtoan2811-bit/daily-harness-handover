#!/usr/bin/env python3
"""refboard.py - REAL reference images before any moodboard, asset sheet or staging decision. Free.
owner, 2026-12-05 (The Interrogation): photos gliding across a steel table and a lamp 40 cm over it were "cringe, not how
people show images on an interrogation table": nothing grounded the staging in how the real thing looks. "for the moodboard
and assets planning, a pinterest + google search images + pexels etc should be taken as ref to gen better assets".

  python3 -I tools/refboard.py SLUG search TOPIC "query" ["query" ...] [--n 8]   Pexels (PEXELS_API_KEY in .env)
  python3 -I tools/refboard.py SLUG add TOPIC URL [--note "..."]                  any image URL (Pinterest pin image,
        Google Images result, a film still page's image) found with the harness browser; source kept
  python3 -I tools/refboard.py SLUG sheet [TOPIC]                                 numbered contact sheet per topic
        -> projects/SLUG/refs/<TOPIC>/sheet.jpg ; refs.json keeps id, file, source url, credit, query, note
  python3 -I tools/refboard.py SLUG pick TOPIC 3 7 --why "..."                     mark the refs the plan follows
  python3 -I tools/refboard.py SLUG check          gate (prompts approval runs it): coverage.md lines
        `REF I3 I4 I5 light -> show_photos` must cover every I<n> in ## INTERACTIONS and the word `light`, and every named
        topic needs >= 3 picked refs + refs/<topic>/observation.md (what the real refs show, in words the prompt then uses)

Rules (research/DIGEST-reference-first.md): every staged action (how a prop is shown, handled, where a light hangs) has
>= 3 real refs on a sheet and ONE written observation ("in every ref the detective lays the photos down facing the
suspect, side by side, and holds a finger on one") before it enters the brief; picked refs are passed to gpt_image_2_6
asset sheets as --image-references (composition and staging only; never copy a face or a logo)."""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import hconf
import os, sys, json, urllib.request, urllib.parse, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
a = sys.argv[1:]
if len(a) < 2: sys.exit(__doc__)
slug, cmd = a[0], a[1]; R = os.path.join(HERE, "..", "projects", slug, "refs")
UA = {"User-Agent": "Mozilla/5.0 (refboard)"}
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
def db(topic):
    p = os.path.join(R, topic, "refs.json"); os.makedirs(os.path.dirname(p), exist_ok=True)
    return p, (json.load(open(p)) if os.path.exists(p) else [])
def get(url, out):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r, open(out, "wb") as f: f.write(r.read())
def save(topic, items):
    p, cur = db(topic); have = {x["source"] for x in cur}; n = max([x["id"] for x in cur] or [0])
    for it in items:
        if it["source"] in have: continue
        n += 1; it["id"] = n; ext = ".jpg"
        it["file"] = f"{n:02d}{ext}"
        try: get(it.pop("img"), os.path.join(R, topic, it["file"]))
        except Exception as e: print("skip", it["source"], e); n -= 1; continue
        cur.append(it); print(f'  {n:02d}  {it.get("title", "")[:70]}  ({it.get("credit", "")})')
    json.dump(cur, open(p, "w"), indent=1)

if cmd == "search":
    topic = a[2]; qs = [q for q in a[3:] if not q.startswith("--") and q != opt("--n")]; k = int(opt("--n", 8))
    key = hconf.secret("PEXELS_API_KEY")
    for q in qs:
        u = "https://api.pexels.com/v1/search?" + urllib.parse.urlencode({"query": q, "per_page": k})
        with urllib.request.urlopen(urllib.request.Request(u, headers={"Authorization": key, **UA}), timeout=30) as r: js = json.load(r)
        print(f'"{q}": {js.get("total_results")} results')
        save(topic, [dict(source=p["url"], img=p["src"]["medium"], credit=p["photographer"] + " / Pexels", query=q, title=p.get("alt", "")) for p in js["photos"]])
elif cmd == "add":
    topic, url = a[2], a[3]
    save(topic, [dict(source=opt("--source", url), img=url, credit=opt("--credit", urllib.parse.urlparse(url).netloc), query="manual", title=opt("--note", ""))])
elif cmd == "pick":
    topic = a[2]; ids = [int(x) for x in a[3:] if x.isdigit()]; p, cur = db(topic)
    for x in cur: x["picked"] = x["id"] in ids
    json.dump(cur, open(p, "w"), indent=1); print("picked", ids, "-", opt("--why", ""))
    op = os.path.join(R, topic, "observation.md"); keep = ""
    if os.path.exists(op):  # 2026-12-06: pick used to overwrite the written observation; keep it, refresh only the Picked/why header
        keep = "\n".join(l for l in open(op, encoding="utf-8").read().splitlines()[1:] if not l.startswith(("Picked:", "Why picked:"))).strip()
    open(op, "w").write(f"# {topic}\nPicked: {ids}\nWhy picked: {opt('--why', '')}\n\n{keep}\n")
elif cmd == "sheet":
    from PIL import Image, ImageDraw, ImageFont
    topics = [a[2]] if len(a) > 2 else sorted(d for d in os.listdir(R) if os.path.isdir(os.path.join(R, d)))
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
    for t in topics:
        _, cur = db(t); TW, TH, cols = 260, 300, 6
        if not cur: continue
        rows = -(-len(cur) // cols); im = Image.new("RGB", (cols * TW, rows * TH + 40), (24, 24, 24)); d = ImageDraw.Draw(im)
        d.text((8, 8), t, fill=(255, 210, 120), font=f)
        for i, x in enumerate(cur):
            try: th = Image.open(os.path.join(R, t, x["file"])).convert("RGB"); th.thumbnail((TW - 8, TH - 8))
            except Exception: continue
            X, Y = (i % cols) * TW + 4, 40 + (i // cols) * TH + 4; im.paste(th, (X, Y))
            d.rectangle((X, Y, X + 38, Y + 28), fill=(255, 210, 120) if x.get("picked") else (0, 0, 0)); d.text((X + 4, Y + 2), f'{x["id"]:02d}', fill=(0, 0, 0) if x.get("picked") else (255, 255, 255), font=f)
        o = os.path.join(R, t, "sheet.jpg"); im.save(o, quality=82); print(o, len(cur), "refs")
elif cmd == "check":
    import re
    cov = open(os.path.join(R, "..", "assets", "coverage.md"), encoding="utf-8").read(); errs = []
    need = set(re.findall(r"^- (I\d+)\b", cov, re.M)) | {"light"}; got = {}
    for ids, t in re.findall(r"^REF\s+(.+?)\s*->\s*(\S+)\s*$", cov, re.M):
        for i in ids.split(): got.setdefault(i, []).append(t)
    for i in sorted(need - set(got), key=lambda x: (len(x), x)): errs.append(f"{i}: no `REF ... -> topic` line in coverage.md")
    for t in sorted({t for v in got.values() for t in v}):
        _, cur = db(t); k = sum(1 for x in cur if x.get("picked"))
        if k < 3: errs.append(f"refs/{t}: {k} picked refs (need >= 3)")
        if not os.path.exists(os.path.join(R, t, "observation.md")): errs.append(f"refs/{t}: no observation.md")
    for e in errs: print("ERROR:", e)
    print("refcheck", "FAIL" if errs else "PASS", f"({len(need)} items, {len(got)} covered)"); sys.exit(1 if errs else 0)
else: sys.exit(__doc__)
