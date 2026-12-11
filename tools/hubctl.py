#!/usr/bin/env python3
"""hubctl.py - the agent's side of the Project Hub (skill: harness-hub). Reads state, marks steps, asks for gated actions. NEVER approves. (!help)

  python3 -I tools/hubctl.py list                                    every project: stage progress, what is next, pending requests
  python3 -I tools/hubctl.py show SLUG                               one project in full (stages, steps, requests, spend)
  python3 -I tools/hubctl.py find WORDS                              projects whose title/slug matches
  python3 -I tools/hubctl.py step SLUG KEY STATE [--label L] [--note N] [--stage S] [--gate credits|publish]
        STATE = todo|doing|waiting|blocked|done|skipped. A credits/publish step cannot be moved to doing/done here: ask instead.
  python3 -I tools/hubctl.py ask SLUG "what you want to do" [--gate credits|publish|other] [--cost "3 takes, ~50 credits"]
        creates a request in the Hub. Then STOP and tell the owner "request #N is waiting in the Hub".
  python3 -I tools/hubctl.py requests [SLUG] [--all]                 pending requests (or all)
  python3 -I tools/hubctl.py note SLUG "what you did or saw"        adds one line to the project's Activity in the Hub (who = agent)
  python3 -I tools/hubctl.py new "Title" [--idea ID]                 create a project (same as the Hub's New project)
Approve / decline / request changes are the owner's clicks in the Hub (http://127.0.0.1:8780); this tool has no such command on purpose."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hub

a = sys.argv[1:]
if not a: print(__doc__); sys.exit(0)
def opt(k, d=""): return a[a.index(k) + 1] if k in a else d
cmd = a[0]
if cmd == "list":
    for s in hub.slugs():
        m = hub.summary(s); bar = "".join({"approved": "#", "changes": "!", "pending": "."}.get(x["state"], ".") for x in m["stages"])
        print(f"{s}  [{bar}] {m['done']}/8  {m['next']}" + (f"  requests:{m['requests']}" if m["requests"] else "") + (f"  doing: {', '.join(m['doing'])}" if m["doing"] else ""))
elif cmd == "show":
    d = hub.detail(a[1]); print(d["title"], "-", d["next"])
    for st in d["stages_full"]: print(f"  {st['id']:10} {st['state']:9} files:{len(st['files']):<3} {st['why'] or st['note']}")
    for x in d["steps"]: print(f"  step {x['key']}: {x['state']} {x.get('note','')}")
    for r in d["requests_all"]: print(f"  request #{r['id']} [{r['status']}] {r['what']} {r.get('cost','')}")
    print(f"  spend: {d['ledger']['actual'] or d['ledger']['est']} credits ({d['ledger']['n']} ledger rows)")
elif cmd == "find":
    q = " ".join(a[1:]).lower()
    for s in hub.slugs():
        if q in s.lower() or q in hub.title(s).lower(): print(s, "-", hub.title(s))
elif cmd == "step":
    slug, key, state = a[1], a[2], a[3]
    if state not in hub.STEP_STATES: sys.exit(f"state must be one of {hub.STEP_STATES}")
    if opt("--gate") in hub.GATED and state in ("doing", "done"): sys.exit("a credits/publish step cannot be moved by the agent: use `ask`")
    st = hub.steps(slug); cur = next((x for x in st if x["key"] == key), None)
    if cur and cur.get("gate") in hub.GATED and state in ("doing", "done"): sys.exit("that step is gated (credits/publish): use `ask` and wait for the owner")
    if not cur: cur = {"key": key}; st.append(cur)
    cur.update(state=state, at=hub.now())
    for k in ("label", "note", "stage", "gate"):
        if opt("--" + k): cur[k] = opt("--" + k)
    cur.setdefault("label", key); hub.jw(os.path.join(hub.pj(slug), "steps.json"), st); print("ok")
elif cmd == "ask":
    slug = a[1]; rs = hub.requests(slug); rid = (max([r["id"] for r in rs]) + 1) if rs else 1
    rs.append({"id": rid, "what": a[2], "gate": opt("--gate", "other"), "cost": opt("--cost"), "status": "pending", "at": hub.now()})
    hub.jw(os.path.join(hub.pj(slug), "requests.json"), rs); print(f"request #{rid} is waiting in the Hub. STOP and tell the owner; do not do it until they approve.")
elif cmd == "requests":
    for s in ([a[1]] if len(a) > 1 and not a[1].startswith("--") else hub.slugs()):
        for r in hub.requests(s):
            if "--all" in a or r["status"] == "pending": print(f"{s} #{r['id']} [{r['status']}] {r['what']} {r.get('cost','')}")
elif cmd == "note":
    if len(a) < 3: sys.exit('usage: hubctl.py note SLUG "text"')
    if a[1] not in hub.slugs(): sys.exit("no such project; `hubctl.py list` shows them")
    hub.log(a[1], "agent", " ".join(a[2:])[:600]); print("ok")
elif cmd == "new":
    slug, err = hub.new_project(a[1], opt("--idea") or None); print(slug or err)
else: print(__doc__)
