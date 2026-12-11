#!/usr/bin/env python3 -I
"""evalscore: score a navigation/planning eval run (evals/tasks.json) from a results.json of {id, answer, calls[, tokens]}. Free, local.
  python3 -I tools/evalscore.py evals/runs/2026-12-11-sonnet.json            # one line per task + totals; exit 1 if any FAIL
  python3 -I tools/evalscore.py RUN.json --tasks evals/tasks.json --json     # machine-readable
A task PASSES when answer.regex matches (case-insensitive), no answer.forbid regex matches, and calls <= max_calls.
results.json = a list (or {"results": [...]}) of {"id": "cut-avg", "answer": "2.5 s, shotcheck.py", "calls": 2, "tokens": 18000}."""
import argparse, json, pathlib, re, sys
R = pathlib.Path(__file__).resolve().parent.parent


def score(tasks, results):
    by = {r["id"]: r for r in results}; rows = []
    for t in tasks:
        r = by.get(t["id"]); a = t["answer"]
        if r is None: rows.append(dict(id=t["id"], ok=False, why="no result", calls=None)); continue
        ans = str(r.get("answer", "")); calls = r.get("calls")
        hit = re.search(a["regex"], ans, re.I) is not None
        bad = [f for f in a.get("forbid", []) if re.search(f, ans, re.I | re.M)]
        over = calls is not None and calls > t["max_calls"]
        why = "" if hit and not bad and not over else "; ".join(x for x in ["wrong answer" if not hit else "", f"forbidden: {bad[0]}" if bad else "", f"{calls} calls > {t['max_calls']}" if over else ""] if x)
        rows.append(dict(id=t["id"], ok=not why, why=why, calls=calls, tokens=r.get("tokens")))
    extra = sorted(set(by) - {t["id"] for t in tasks})
    return rows, extra


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("results"); ap.add_argument("--tasks", default=str(R / "evals/tasks.json")); ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    tasks = json.loads(pathlib.Path(a.tasks).read_text())["tasks"]
    res = json.loads(pathlib.Path(a.results).read_text()); res = res["results"] if isinstance(res, dict) else res
    rows, extra = score(tasks, res)
    n = sum(r["ok"] for r in rows); calls = sum(r["calls"] or 0 for r in rows); toks = sum(r.get("tokens") or 0 for r in rows)
    if a.json: print(json.dumps(dict(pass_=n, total=len(rows), calls=calls, tokens=toks, rows=rows, unknown_ids=extra), indent=1))
    else:
        for r in rows: print(f"{'PASS' if r['ok'] else 'FAIL'} {r['id']:<15} calls={r['calls']}" + (f"  ({r['why']})" if r["why"] else ""))
        print(f"score {n}/{len(rows)}  calls {calls}  tokens {toks or 'n/a'}" + (f"  unknown ids: {extra}" if extra else ""))
    return 0 if n == len(rows) else 1


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
