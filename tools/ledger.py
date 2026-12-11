#!/usr/bin/env python3
"""ledger.py - credit ledger + rung pre-conditions. Free, local.

  python3 -I tools/ledger.py init  --slug S --budget 2400
  python3 -I tools/ledger.py add   --slug S --rung R3 --scene bathroom --desc "..." --est 90 --change "one change" [--draft-job ID]
  python3 -I tools/ledger.py close --slug S --id 4 --actual 90 --job JOB --verdict keep|partial|fail [--failure F13]
  python3 -I tools/ledger.py status --slug S
  python3 -I tools/ledger.py voice --slug S --kind tts|music --desc "voice A take" --chars 586 [--check]
      ElevenLabs spend: TTS in chars; music logs --chars 0 with its length in --desc. Own file voice.csv, cap budget.json "voice_cap" (default 2000 chars/short, Tell digest
      2026-12-04). --check only tests whether N more chars fit the cap (exit 1 if not); vo_take.py runs it before voicing.

Pre-conditions (add refuses otherwise):
  R3+ needs projects/S/gate-<scene>.md containing a line 'GO'
  R4  also needs --draft-job and a previous keep/partial verdict on that job
  any rung: --change required after the first R3 attempt of a scene (one change per attempt)
"""
import argparse, csv, json, os, sys, datetime

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "projects")
FIELDS = ["id", "ts", "rung", "scene", "desc", "est", "actual", "change", "draft_job", "job", "verdict", "failure"]

def paths(slug):
    d = os.path.join(BASE, slug); os.makedirs(d, exist_ok=True)
    return os.path.join(d, "ledger.csv"), os.path.join(d, "budget.json"), d

def rows(p):
    if not os.path.exists(p): return []
    with open(p, newline="") as f: return list(csv.DictReader(f))

def write(p, rs):
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, FIELDS); w.writeheader(); w.writerows(rs)

VFIELDS = ["id", "ts", "kind", "desc", "chars"]
def vrows(d):
    p = os.path.join(d, "voice.csv")
    if not os.path.exists(p): return p, []
    with open(p, newline="") as f: return p, list(csv.DictReader(f))
def vcap(bp): return (json.load(open(bp)).get("voice_cap") if os.path.exists(bp) else None) or 2000

def status(slug):
    lp, bp, d = paths(slug); rs = rows(lp)
    _, vr = vrows(d)
    if vr: print(f"voice: {sum(int(r['chars'] or 0) for r in vr)} chars in {len(vr)} calls | cap {vcap(bp)}")
    b = json.load(open(bp))["budget"] if os.path.exists(bp) else None
    spent = sum(float(r["actual"] or 0) for r in rs)
    pend = sum(float(r["est"] or 0) for r in rs if not r["actual"])
    print(f"spent {spent:.0f} | pending est {pend:.0f}" + (f" | budget {b} | remaining {b-spent-pend:.0f}" if b else ""))
    if b and spent + pend > 0.8 * b: print("WARN: >80% of budget committed, stop and re-plan")
    by = {}
    for r in rs: by[r["rung"]] = by.get(r["rung"], 0) + float(r["actual"] or r["est"] or 0)
    print("by rung:", {k: round(v) for k, v in sorted(by.items())})

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("cmd")
    for k in ("slug", "rung", "scene", "desc", "change", "draft-job", "job", "verdict", "failure", "kind"): ap.add_argument("--" + k)
    ap.add_argument("--chars", type=int, default=0); ap.add_argument("--check", action="store_true")
    for k in ("est", "actual", "budget", "id"): ap.add_argument("--" + k, type=float)
    a = ap.parse_args(); slug = a.slug or "default"
    lp, bp, d = paths(slug); rs = rows(lp)
    if a.cmd == "init":
        json.dump({"budget": a.budget or 0}, open(bp, "w")); write(lp, rs); print("ok"); return
    if a.cmd == "status": status(slug); return
    if a.cmd == "voice":
        vp, vr = vrows(d); used = sum(int(r["chars"] or 0) for r in vr); cap = vcap(bp)
        if a.check:
            if used + a.chars > cap: sys.exit(f"REFUSED: voice {used}+{a.chars} chars > cap {cap} (set budget.json voice_cap, or --over-cap in vo_take)")
            print(f"voice ok: {used}+{a.chars} of {cap} chars"); return
        vr.append(dict(id=len(vr) + 1, ts=datetime.datetime.now().isoformat(timespec="seconds"), kind=a.kind or "tts", desc=a.desc or "", chars=a.chars))
        with open(vp, "w", newline="") as f:
            w = csv.DictWriter(f, VFIELDS); w.writeheader(); w.writerows(vr)
        print(f"voice logged #{len(vr)}: {used + a.chars}/{cap} chars"); return
    if a.cmd == "add":
        r = a.rung or ""
        import subprocess
        gr = subprocess.run([sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "gate.py"), "require", slug, r])
        if gr.returncode: sys.exit(1)
        if r in ("R3", "R4"):
            g = os.path.join(d, f"gate-{a.scene}.md")
            if not (os.path.exists(g) and any(l.strip().startswith("GO") for l in open(g))):
                sys.exit(f"REFUSED: {g} missing or not GO (run rv-slop-gate)")
            prev = [x for x in rs if x["rung"] == "R3" and x["scene"] == a.scene]
            if r == "R3" and prev and not a.change:
                sys.exit("REFUSED: --change required (one change per attempt)")
            if prev and prev[-1]["verdict"] == "fail" and prev[-1]["failure"] and prev[-1]["failure"] == a.failure and r == "R3":
                print("NOTE: same failure id twice at R3: diagnose reference/prompt before spending")
        if r == "R4":
            if not a.__dict__["draft_job"]: sys.exit("REFUSED: R4 needs --draft-job")
            ok = [x for x in rs if x["job"] == a.__dict__["draft_job"] and x["verdict"] in ("keep", "partial")]
            if not ok: sys.exit("REFUSED: draft job has no keep/partial verdict logged")
        if os.path.exists(bp):
            b = json.load(open(bp))["budget"]
            spent = sum(float(x["actual"] or x["est"] or 0) for x in rs)
            if b and spent + (a.est or 0) > b: sys.exit(f"REFUSED: would exceed budget {b} (committed {spent:.0f})")
        nid = len(rs) + 1
        rs.append(dict(id=nid, ts=datetime.datetime.now().isoformat(timespec="seconds"), rung=r, scene=a.scene or "", desc=a.desc or "",
                       est=a.est or "", actual="", change=a.change or "", draft_job=a.__dict__["draft_job"] or "", job="", verdict="", failure=""))
        write(lp, rs); print(f"logged #{nid}"); status(slug); return
    if a.cmd == "close":
        for x in rs:
            if int(x["id"]) == int(a.id):
                x["actual"] = a.actual if a.actual is not None else x["est"]
                x["job"] = a.job or x["job"]; x["verdict"] = a.verdict or ""; x["failure"] = a.failure or ""
        write(lp, rs); status(slug); return
    sys.exit("unknown command")

if __name__ == "__main__":
    main()
