#!/usr/bin/env python3
"""Daily short: python3 tools/daily.py <data.json> [out_dir]  -> renders a 16 s 9:16 Hyperframes short, zero credits.
Data schema: templates/daily-short/example/example-cupshe.json (all numbers must be real or labelled estimates)."""
import json,shutil,subprocess,sys,pathlib,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import hconf
root=pathlib.Path(__file__).resolve().parent.parent; T=root/'templates/daily-short'
if len(sys.argv)<2: sys.exit('usage: python3 tools/daily.py <data.json> [out_dir]\n  try: python3 tools/daily.py templates/daily-short/example/example-cupshe.json /tmp/daily-demo')
d=json.loads(pathlib.Path(sys.argv[1]).read_text()); src=pathlib.Path(sys.argv[1]).resolve().parent
name=d['store'].split('.')[0]
out=pathlib.Path(sys.argv[2]) if len(sys.argv)>2 else root/'projects'/f'daily-{name}'
(out/'media').mkdir(parents=True,exist_ok=True); shutil.copytree(T/'fonts',out/'fonts',dirs_exist_ok=True)
for f in ['hyperframes.json','package.json','meta.json']:
    if (T/f).exists(): shutil.copy(T/f,out/f)
imgs=[p['img'] for p in d['products']]+d['ads']+[d['plate']]
for im in imgs:
    for base in (src/'img',src,src.parent):
        if (base/im).exists(): shutil.copy(base/im,out/'media'/im); break
    else: sys.exit(f'missing image {im}')
K=lambda n:'$%dK'%round(n/1000)
d['total']=K(sum(p['est'] for p in d['products']))
d['range']=f"{K(sum(p['lo'] for p in d['products']))} — {K(sum(p['hi'] for p in d['products']))}"
h=(T/'index.template.html').read_text()
for i,a in enumerate(d['ads'],1): h=h.replace('{{ad_img%d}}'%i,a)
h=h.replace('{{plate}}',d['plate']).replace('{{duration}}','16.1').replace('{{data_json}}',json.dumps({'store':d['store'],'products':d['products']}))
B=hconf.brand(); h=h.replace('{{brand_name}}',B['name']).replace('{{brand_domain}}',B['domain']).replace('{{brand_tld}}',B['domain'].rsplit('.',1)[-1])
for k in ['kicker','tagline','ad_tag','ad2','ad3','ad45','ad_big','live_line','total','range']: h=h.replace('{{%s}}'%k,d[k])
(out/'index.html').write_text(h)
subprocess.run(['npx','--yes','hyperframes@0.8.147','render','-o',str(out/'out.mp4')],cwd=out,check=True)
print('wrote',out/'out.mp4')
