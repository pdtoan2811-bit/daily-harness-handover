#!/usr/bin/env python3 -I
"""test_shotplan: the planner must never emit a plan that shotcheck's rules would reject after --fit, and every recipe/template must sum to 100%."""
import importlib.util, pathlib, sys
R = pathlib.Path(__file__).resolve().parent.parent
sp = importlib.util.spec_from_file_location("shotplan", R / "tools/shotplan.py"); S = importlib.util.module_from_spec(sp); sp.loader.exec_module(S)
bad = []
for k, r in S.G["recipes"].items():
    assert sum(b[1] for b in r["beats"]) == 100 and all(len(b) == 8 for b in r["beats"]), k
    for d in (15, 30, 45, 60):
        o = S.fit(S.plan(k, d, "cut", 15)); c = o["check"]; n, t = S.still_info(o["shots"])
        if not (c["avg_s"] <= 2.5 and c["max_s"] <= 4.0 and (t == 0 or n / t <= 0.25)): bad.append((k, d, c))
for k, t in S.G["templates"].items():
    assert sum(s[1] for s in t["segments"]) == 100, k
    for d in (15, 30, 45, 60):
        c = S.fit(S.plan_template(k, d, "cut"))["check"]
        if not (c["avg_s"] <= 2.5 and c["max_s"] <= 4.0): bad.append((k, d, c))
print("shotplan tests: " + ("OK" if not bad else f"{len(bad)} FAIL {bad[:3]}")); sys.exit(1 if bad else 0)
