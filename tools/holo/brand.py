"""holo brand: end-card / logo / font / token parts come from the BRAND INDEX: local/brand/index.json = {"scene.endflight": "/abs/path", "logo.lockup-white": "...", ...}. The resolved path + sha256 of every part are cached in edit/<main>/brand.json; check.py compares that cache with the index NOW and with what the built composition contains."""
import hashlib, json, os, pathlib, subprocess
INDEX = pathlib.Path(__file__).resolve().parent.parent.parent / 'local' / 'brand' / 'index.json'
# the parts an AI realism end card is made of (studio brand ids)
PARTS = {'scene': 'scene.endflight', 'logo': 'logo.lockup-white', 'tokens': 'tokens.kit', 'font_inter': 'font.inter-0', 'font_serif': 'font.instrumentserif-4', 'font_mono': 'font.ibmplexmono-5'}
def sha(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def resolve(bid):
    idx = json.loads(INDEX.read_text()) if INDEX.exists() else {}
    if bid not in idx: raise SystemExit(f'holo brand: {INDEX} has no {bid}. Add "{bid}": "/abs/path" (see local/brand/README.md)')
    p = pathlib.Path(os.path.expanduser(idx[bid]))
    if not p.is_absolute(): p = INDEX.parent / p
    if not p.exists(): raise SystemExit(f'holo brand: {bid} resolves to {p} which does not exist')
    return p
def resolve_all(parts=PARTS):
    return {k: {'id': bid, 'path': str(resolve(bid)), 'sha256': sha(resolve(bid))} for k, bid in parts.items()}
def write(out_dir, info):
    (pathlib.Path(out_dir)/'brand.json').write_text(json.dumps({'_doc': 'resolved from the studio brand index at build time (tools/holo/brand.py); holo.py check compares it with the index and the built end card', 'parts': info}, indent=1))
def read(out_dir):
    p = pathlib.Path(out_dir)/'brand.json'; return json.loads(p.read_text())['parts'] if p.exists() else None
