#!/usr/bin/env python3
"""Idea bench. python3 tools/ideas.py top [n] | add --title T --family F ... | done <id> --views N --note T
Score = hook*2 + proof*2 + effort + fit + novelty (each 0-5, max 35). cost_cr>0 caps effort at 3. Only status idea/ready ranked."""
import csv,sys,pathlib,argparse,datetime
F=pathlib.Path(__file__).resolve().parent.parent/'ideas/backlog.csv'
rows=list(csv.DictReader(F.open())); cols=list(rows[0].keys())
def save():
    with F.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=cols); w.writeheader(); w.writerows(rows)
def score(r):
    e=int(r['effort_s']); e=min(e,3) if float(r['cost_cr'] or 0)>0 else e
    return 2*int(r['hook_s'])+2*int(r['proof_s'])+e+int(r['fit_s'])+int(r['novelty_s'])
a=sys.argv[1:] or ['top']
if a[0]=='top':
    n=int(a[1]) if len(a)>1 else 5
    for r in sorted([r for r in rows if r['status'] in('idea','ready')],key=score,reverse=True)[:n]:
        print(f"{score(r):>2}/35  #{r['id']:<3} [{r['family']}] {r['title']}  ({r['cost_cr']} cr, {r['status']})")
elif a[0]=='add':
    p=argparse.ArgumentParser(); p.add_argument('cmd')
    for c in cols:
        if c not in('id','status'): p.add_argument('--'+c,default='0' if c.endswith('_s') or c=='cost_cr' else '')
    ns=vars(p.parse_args(a)); ns.pop('cmd'); ns['id']=str(max(int(r['id']) for r in rows)+1); ns['status']='idea'
    rows.append(ns); save(); print('added #'+ns['id'])
elif a[0]=='done':
    p=argparse.ArgumentParser(); p.add_argument('cmd'); p.add_argument('id'); p.add_argument('--views',default=''); p.add_argument('--note',default='')
    ns=p.parse_args(a)
    for r in rows:
        if r['id']==ns.id: r.update(status='posted',views=ns.views,note=ns.note,posted=datetime.date.today().isoformat())
    save(); print('posted #'+ns.id)
