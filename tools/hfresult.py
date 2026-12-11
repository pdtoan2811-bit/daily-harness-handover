#!/usr/bin/env python3
"""hfresult.py - fetch the REAL result of a Higgsfield job by its hfgen --tag, from the hfgen ledger.

Why (2026-12-04, twice in one day): an hfgen --out folder holds every URL of the job: the result, a "_min" preview,
the uploaded reference images (our own character sheet came back as "the keyframe" 13 times) and, for soul_cinematic,
the style's stock sample photo. The result is the hf_<date>_<first job id>.<ext> URL that is not _min.

  from hfresult import fetch; fetch(tag, dst_png)      python3 -I tools/hfresult.py TAG DST"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import hconf
import json, os, sys, urllib.request
LOG = str(hconf.HF_LEDGER)
def result_url(tag):
    hit = None
    for l in open(LOG, encoding="utf-8"):
        try: d = json.loads(l)
        except Exception: continue
        if d.get("tag") == tag and d.get("kind") == "create": hit = d
    if not hit: return None
    jid = (hit.get("jobIds") or [""])[0]
    us = [u for u in hit.get("urls") or [] if "/hf_" in u and jid in u and "_min." not in u]
    return us[0] if us else None
def fetch(tag, dst):
    u = result_url(tag)
    if not u: return False
    tmp = dst + ".dl"; urllib.request.urlretrieve(u, tmp)
    if dst.lower().endswith(".png") and not u.lower().endswith(".png"):
        from PIL import Image; Image.open(tmp).convert("RGB").save(dst); os.remove(tmp)
    else: os.replace(tmp, dst)
    return True
if __name__ == "__main__":
    print("ok" if fetch(sys.argv[1], sys.argv[2]) else "no result for tag")
