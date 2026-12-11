#!/usr/bin/env python3 -I
"""geminiimg: generate/edit ONE image with an EXPLICIT Google image model id over the Gemini API (the model is provable: it is in the request and the response). Costs real money (no free tier).
  python3 -I tools/geminiimg.py models                                   # ids, price per image, status (from Google's docs, 2026-12-11)
  python3 -I tools/geminiimg.py gen --prompt "..." --dst out.png [--model gemini-nano-banana-3] [--size 1K|2K|4K] [--aspect 16:9] [--ref a.png ...] --dry-run
  python3 -I tools/geminiimg.py gen ... --yes                            # really call the API (needs GEMINI_API_KEY, a paid-tier AI Studio key)
Rules: quote first (--dry-run prints model, refs, size and the estimated dollars, sends nothing); never runs without --yes; max 14 refs; logs model + modelVersion + usage to $HARNESS_HOME/state/gemini-img-usage.jsonl.
STATUS: the request shape is the classic generateContent REST call and is UNTESTED against the live API (no key was available when written); test with ONE image first and read `modelVersion` in the log line.
Why this exists: agy's generate_image tool takes no model argument and caps refs at 3 (research/KNOWLEDGE note 2026-12-11); the model it uses is unknown."""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import hconf
import base64, json, mimetypes, os, sys, time, urllib.request, urllib.error
BASE = os.environ.get("GEMINI_API_BASE", "https://generativelanguage.googleapis.com/v1beta")
DEFAULT_MODEL = "gemini-nano-banana-3"
# id -> (status, {size: dollars per image}), from https://aistudio.google.com/docs/pricing and /docs/models (2026-12-11; re-check before relying)
MODELS = {
    "gemini-nano-banana-3": ("new", {"1K": 0.0336, "2K": 0.0504, "4K": 0.113, "8K": 0.3402}),
    "gemini-nano-banana-2.1": ("stable", {"1K": 0.0336, "2K": 0.0504, "4K": 0.113}),
    "gemini-3.1-flash-image": ("stable", {"0.5K": 0.045, "1K": 0.067, "2K": 0.101, "4K": 0.151}),
    "gemini-3-pro-image": ("stable", {"1K": 0.134, "2K": 0.134, "4K": 0.24}),
    "gemini-2.5-flash-image": ("deprecated, shuts down 2027-03-15", {"1K": 0.039}),
}
MAX_REFS = 14
LOG = str(hconf.STATE / "gemini-img-usage.jsonl")

def cost(model, size):
    return MODELS.get(model, ("", {}))[1].get(size)

def build_request(model, prompt, refs, aspect, size):
    parts = [{"text": prompt}]
    for p in refs[:MAX_REFS]:
        mime = mimetypes.guess_type(p)[0] or "image/png"
        parts.append({"inlineData": {"mimeType": mime, "data": base64.b64encode(open(p, "rb").read()).decode()}})
    body = {"contents": [{"role": "user", "parts": parts}],
            "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": aspect, "imageSize": size}}}
    return f"{BASE}/models/{model}:generateContent", body

def parse_response(resp):
    """-> (png/jpeg bytes or None, modelVersion, usageMetadata, text)."""
    img = None; txt = ""
    for c in resp.get("candidates", []):
        for part in (c.get("content") or {}).get("parts", []):
            d = part.get("inlineData") or part.get("inline_data")
            if d and d.get("data") and img is None: img = base64.b64decode(d["data"])
            if part.get("text"): txt += part["text"]
    return img, resp.get("modelVersion") or resp.get("model_version"), resp.get("usageMetadata"), txt

def generate(prompt, dst, model=DEFAULT_MODEL, size="2K", aspect="1:1", refs=None, yes=False, dry_run=False, timeout=180, slug=""):
    refs = list(refs or [])
    if len(refs) > MAX_REFS: return False, f"refused: {len(refs)} refs > {MAX_REFS}"
    for p in refs:
        if not os.path.exists(p): return False, f"refused: ref not found: {p}"
    usd = cost(model, size)
    if usd is None: return False, f"refused: no price known for {model} at {size}; run `models` (unknown model or size)"
    quote = f"{model} {size} {aspect}, {len(refs)} refs, about ${usd:.4f} (real money, no free tier)"
    if dry_run or not yes: return True, f"DRY-RUN (nothing sent): {quote}. Add --yes to call the API."
    key = os.environ.get("GEMINI_API_KEY")
    if not key: return False, "refused: set GEMINI_API_KEY (paid-tier AI Studio key). Nothing was sent."
    url, body = build_request(model, prompt, refs, aspect, size)
    t0 = time.time()
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "x-goog-api-key": key})
    try: resp = json.loads(urllib.request.urlopen(req, timeout=timeout).read())
    except urllib.error.HTTPError as e: return False, f"FAIL HTTP {e.code}: {e.read()[:300].decode(errors='replace')}"
    except Exception as e: return False, f"FAIL: {e}"
    img, mv, usage, txt = parse_response(resp)
    ok = bool(img)
    if ok: os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True); open(dst, "wb").write(img)
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    open(LOG, "a").write(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "slug": slug, "backend": "gemini", "requested_model": model, "modelVersion": mv, "size": size, "aspect": aspect, "refs": len(refs), "usage": usage, "est_usd": usd, "dst": os.path.abspath(dst), "ok": ok, "duration_s": round(time.time() - t0, 2)}) + "\n")
    if not ok: return False, f"FAIL: no image in response ({(txt or json.dumps(resp))[:200]})"
    note = "" if (mv or "").startswith(model) or not mv else f"  NOTE modelVersion '{mv}' differs from requested '{model}'"
    return True, f"ok ({model}, modelVersion={mv}, ~${usd:.4f}, {round(time.time() - t0, 1)}s){note}"

def main(a):
    if not a or a[0] not in ("models", "gen"): print(__doc__); return 0
    if a[0] == "models":
        for k, (st, pr) in MODELS.items(): print(f"{k:26} {st:34} " + "  ".join(f"{s}=${v}" for s, v in pr.items()))
        print("prices: Google docs 2026-12-11; batch is about half; refs max 14"); return 0
    def opt(n, d=None): return a[a.index(n) + 1] if n in a else d
    ok, msg = generate(prompt=opt("--prompt"), dst=opt("--dst"), model=opt("--model", DEFAULT_MODEL), size=opt("--size", "2K"), aspect=opt("--aspect", "1:1"),
                       refs=[a[i + 1] for i, x in enumerate(a) if x == "--ref"], yes="--yes" in a, dry_run="--dry-run" in a, slug=opt("--slug", ""))
    print(msg); return 0 if ok else 1

if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
