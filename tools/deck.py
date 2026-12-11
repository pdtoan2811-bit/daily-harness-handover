#!/usr/bin/env python3
"""deck.py - draw fresh idea combinations from ideas/decks/*.csv, skipping cards used recently. Free, local.
  python3 -I tools/deck.py draw [N]            N combos (trope, setting, mechanism, twist, emotion) respecting cooldowns
  python3 -I tools/deck.py log IDEA CARD...    record an idea's cards in ideas/bench/log.jsonl (date = today)
Cooldowns (days): trope 7, setting 14, twist 10, mechanism 0 (proof decides), emotion 3. Edit COOL to tune.
Mechanism cards marked TO PULL need real data from your data source before the story is written."""
import csv, json, random, sys, datetime, pathlib
B = pathlib.Path(__file__).resolve().parent.parent / "ideas"; COOL = {"T": 7, "S": 14, "W": 10, "M": 0, "E": 3}
deck = {k: list(csv.DictReader(open(B / "decks" / f))) for k, f in (("T", "tropes.csv"), ("S", "settings.csv"), ("M", "mechanisms.csv"), ("W", "twists.csv"), ("E", "emotions.csv"))}
log = [json.loads(l) for l in open(B / "bench" / "log.jsonl")] if (B / "bench" / "log.jsonl").exists() else []
today = datetime.date.today()
def recent(cid):
    k = cid[0]
    return any(cid in r["cards"] and (today - datetime.date.fromisoformat(r["date"])).days < COOL[k] for r in log)
a = sys.argv[1:] or ["draw"]
if a[0] == "draw":
    n = int(a[1]) if len(a) > 1 else 5; seen = set()
    for _ in range(n):
        pick = {k: random.choice([c for c in v if not recent(c["id"])] or v) for k, v in deck.items()}
        key = tuple(p["id"] for p in pick.values())
        if key in seen: continue
        seen.add(key)
        print(" | ".join(f'{p["id"]} {p["card"]}' for p in pick.values()))
elif a[0] == "log":
    with open(B / "bench" / "log.jsonl", "a") as f: f.write(json.dumps({"date": str(today), "idea": a[1], "cards": a[2:]}) + "\n")
    print("logged")
