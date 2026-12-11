#!/usr/bin/env python3
"""imggen.py - unified image-generation router for the harness.

Default backend: hf (Higgsfield via hfgen.mjs + hfresult.py; override with IMGGEN_BACKEND or --backend).
Optional backend: agy (headless Antigravity image subagent, 0 Higgsfield credits; image MODEL self-reported as Nano Banana 3 but unverified, not selectable; max 3 refs).
Pinned-model backend: gemini (tools/geminiimg.py: explicit model id e.g. gemini-nano-banana-3, up to 14 refs, costs dollars, needs GEMINI_API_KEY and --yes).

Features:
- Deterministic @tag -> local image resolver:
    1) project override: projects/<slug>/assets/coverage.md (## REFERENCE MAP, if file exists)
    2) house cast fallback: ideas/cast/<handle>_sheet.png | <handle>_ref.png | <handle>.png
  One-off project outfits stay in projects/<slug>/assets/people/ and never overwrite ideas/cast/.
- Quota safety guard: checks `agy usage` before agy batches (default floor: 15% of 5-hour Gemini pool).
- Format normalization: converts agy .jpg artifacts to exact dst (.png) so all downstream tools work unchanged.
- Telemetry: logs every agy image call to $HARNESS_HOME/state/agy-img-usage.jsonl.

CLI usage:
  python3 -I tools/imggen.py quota
  python3 -I tools/imggen.py resolve SLUG "prompt mentioning @mira and @theo"
  python3 -I tools/imggen.py gen --prompt "..." --dst out.png [--aspect 16:9] [--ref a.png ...] [--slug S] [--backend agy|gemini|hf] [--model gemini-nano-banana-3 --size 2K --cost --yes: gemini only]
  python3 -I tools/imggen.py sync-cast HANDLE SOURCE_PATH_OR_URL [--element-id ID]
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import hconf
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, ".."))
HF = str(hconf.HFGEN)
BRAIN_DIR = os.path.expanduser("~/.gemini/antigravity-cli/brain")
USAGE_LOG = str(hconf.STATE / "agy-img-usage.jsonl")
DEFAULT_BACKEND = os.environ.get("IMGGEN_BACKEND", "hf")
AGY_MAX_REFS = 3
DEFAULT_QUOTA_FLOOR = int(os.environ.get("AGY_QUOTA_FLOOR", "15"))

# Find ideas/cast in this repo or parent main repo (for git worktrees)
def cast_dirs():
    dirs = [os.path.join(REPO, "ideas", "cast")]
    parent_main = os.path.abspath(os.path.join(REPO, "..", "..", "ideas", "cast"))
    if os.path.isdir(parent_main) and parent_main not in dirs:
        dirs.append(parent_main)
    return [d for d in dirs if os.path.isdir(d)]


def parse_agy_usage():
    """Return dict {'five_hr': int|None, 'weekly': int|None, 'raw': str} from `agy usage`."""
    try:
        r = subprocess.run(["agy", "usage"], capture_output=True, text=True, timeout=20)
        out = r.stdout + "\n" + r.stderr
    except Exception as e:
        return {"five_hr": None, "weekly": None, "raw": str(e)}
    five = re.search(r"Gemini Models\s+Five Hour Limit Remaining\s+(\d+)%", out)
    week = re.search(r"Gemini Models\s+Weekly Limit Remaining\s+(\d+)%", out)
    return {
        "five_hr": int(five.group(1)) if five else None,
        "weekly": int(week.group(1)) if week else None,
        "raw": out.strip(),
    }


def check_agy_quota(min_pct=DEFAULT_QUOTA_FLOOR, force=False):
    """Ensure Gemini 5-hour remaining quota is above min_pct unless force=True."""
    u = parse_agy_usage()
    if not force and u["five_hr"] is not None and u["five_hr"] < min_pct:
        raise RuntimeError(
            f"refused: agy Gemini 5-hour quota is {u['five_hr']}% (< {min_pct}% floor). "
            f"Pass --force or switch to --backend hf."
        )
    return u


def _coverage_map(project_dir):
    """Parse `## REFERENCE MAP` lines `- @tag -> relpath` from assets/coverage.md."""
    out = {}
    if not project_dir:
        return out
    cov = os.path.join(project_dir, "assets", "coverage.md")
    if not os.path.exists(cov):
        return out
    text = open(cov, encoding="utf-8").read()
    for m in re.finditer(r"^\s*-\s*(@[A-Za-z0-9_]+)\s*->\s*(\S+)", text, re.M):
        tag, rel = m.group(1), m.group(2).strip()
        cand = os.path.join(project_dir, rel)
        if os.path.exists(cand):
            out[tag] = os.path.abspath(cand)
    return out


def _cast_file(handle):
    """Find house cast sheet for handle (e.g. mira -> ideas/cast/mira_sheet.png)."""
    names = [
        f"{handle}_sheet.png",
        f"{handle}_ref.png",
        f"{handle}.png",
        f"{handle}_sheet.jpg",
        f"{handle}_ref.jpg",
        f"{handle}.jpg",
    ]
    for d in cast_dirs():
        for fn in names:
            p = os.path.join(d, fn)
            if os.path.exists(p):
                return os.path.abspath(p)
    return None


def resolve_tags(prompt, project_dir=None, extra_refs=None):
    """Resolve @tags in prompt to (bound_prompt, ordered_ref_paths).

    Resolution order per @tag:
      1. projects/<slug>/assets/coverage.md `## REFERENCE MAP` (if file exists on disk)
      2. ideas/cast/<handle>_sheet.png | <handle>_ref.png | <handle>.png
    Extra refs (e.g., REFS: / IMAGES:) are appended deduplicated.
    """
    cov = _coverage_map(project_dir)
    refs = []
    tag_bindings = []
    seen_paths = set()

    def add_ref(path, label=None):
        ap = os.path.abspath(path)
        if not os.path.exists(ap):
            return None
        if ap not in seen_paths:
            seen_paths.add(ap)
            refs.append(ap)
        idx = refs.index(ap) + 1
        if label:
            tag_bindings.append((idx, label, ap))
        return idx

    # First attach explicit extra_refs so @Image 1 etc. keep their expected order
    for r in (extra_refs or []):
        if r and os.path.exists(r):
            add_ref(r)

    # Then resolve any @tags referenced in the prompt (skip @Image / @imageN)
    tags = []
    for t in re.findall(r"@[a-z][a-z0-9_]*", prompt):
        if re.fullmatch(r"@image\d*", t):
            continue
        if t not in tags:
            tags.append(t)

    for tag in tags:
        handle = tag[1:]
        path = cov.get(tag) or _cast_file(handle)
        if path:
            add_ref(path, label=tag)

    if not tag_bindings:
        return prompt, refs

    header_lines = ["ATTACHED CHARACTER/ASSET REFERENCES (match identity, wardrobe, and design strictly):"]
    for idx, label, ap in tag_bindings:
        header_lines.append(f"- Reference image #{idx} ({os.path.basename(ap)}) = {label}")
    bound = "\n".join(header_lines) + "\n\n" + prompt
    return bound, refs


def _save_as_target(src, dst):
    """Copy or convert src image to dst (converts to PNG if dst ends with .png)."""
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
    if dst.lower().endswith(".png") and not src.lower().endswith(".png"):
        try:
            from PIL import Image
            Image.open(src).save(dst, "PNG")
            return
        except Exception:
            r = subprocess.run(
                ["ffmpeg", "-v", "error", "-y", "-i", src, dst],
                capture_output=True,
                text=True,
            )
            if r.returncode == 0 and os.path.exists(dst):
                return
    shutil.copy2(src, dst)


def _log_agy_usage(entry):
    try:
        os.makedirs(os.path.dirname(USAGE_LOG), exist_ok=True)
        with open(USAGE_LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
    except Exception:
        pass


def _extract_image_path(resp_text, conv_id=None):
    """Find generated image path from agy JSON response or conversation artifact dir."""
    if resp_text:
        for m in re.finditer(r"(/[^\s\"'`<>]+\.(?:png|jpe?g|webp))", resp_text, re.I):
            p = m.group(1)
            if os.path.exists(p):
                return p
    if conv_id:
        cdir = os.path.join(BRAIN_DIR, conv_id)
        if os.path.isdir(cdir):
            imgs = []
            for ext in ("*.png", "*.jpg", "*.jpeg", "*.webp"):
                imgs.extend(glob.glob(os.path.join(cdir, ext)))
            if imgs:
                imgs.sort(key=os.path.getmtime, reverse=True)
                return imgs[0]
    return None


def generate_agy(
    prompt,
    dst,
    aspect="16:9",
    refs=None,
    tag="",
    slug="",
    project_dir=None,
    timeout=240,
    force=False,
    skip_quota_check=False,
):
    """Generate/edit one image via headless `agy -p` invoking `image-generator`."""
    if not skip_quota_check:
        check_agy_quota(force=force)

    bound_prompt, all_refs = resolve_tags(prompt, project_dir=project_dir, extra_refs=refs)
    if len(all_refs) > AGY_MAX_REFS:      # agy's generate_image accepts at most 3 image_paths (error string in the agy binary); never send more silently
        print(f"WARN agy takes at most {AGY_MAX_REFS} refs; using the first {AGY_MAX_REFS} of {len(all_refs)}: dropped {[os.path.basename(x) for x in all_refs[AGY_MAX_REFS:]]}. Use --backend gemini for up to 14.", file=sys.stderr)
        all_refs = all_refs[:AGY_MAX_REFS]
    ref_block = ""
    if all_refs:
        lines = [f"Reference image #{i}: {p}" for i, p in enumerate(all_refs, 1)]
        ref_block = (
            "Attach and use ALL of the following local reference images in exact order "
            "(if the prompt says @Image 1 or Reference image #1, it refers to #1 below):\n"
            + "\n".join(lines)
            + "\n\n"
        )

    instruction = (
        f"Use the image-generator subagent to generate/edit ONE image with aspect ratio {aspect}.\n"
        f"{ref_block}"
        f"Prompt:\n{bound_prompt}\n\n"
        f"Return ONLY the absolute saved image file path."
    )

    t0 = time.time()
    cmd = [
        "agy",
        "-p",
        instruction,
        "--dangerously-skip-permissions",
        "--output-format",
        "json",
        "--print-timeout",
        f"{timeout}s",
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout + 30)
    elapsed = round(time.time() - t0, 2)

    conv_id = None
    resp_text = r.stdout
    try:
        # Parse last JSON object on stdout
        for line in reversed(r.stdout.strip().splitlines()):
            line = line.strip()
            if line.startswith("{") and line.endswith("}"):
                data = json.loads(line)
                conv_id = data.get("conversation_id")
                resp_text = data.get("response", "")
                break
    except Exception:
        pass

    src = _extract_image_path(resp_text, conv_id=conv_id)
    ok = bool(src and os.path.exists(src))
    if ok:
        _save_as_target(src, dst)

    _log_agy_usage(
        {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "slug": slug,
            "tag": tag,
            "backend": "agy",
            "aspect": aspect,
            "refs": len(all_refs),
            "dst": os.path.abspath(dst),
            "src": src,
            "conv_id": conv_id,
            "image_model": "unknown (agy generate_image has no model argument and does not report one)",
            "duration_s": elapsed,
            "ok": ok,
        }
    )
    if ok:
        return True, f"ok (agy, 0 cr, {elapsed}s, {len(all_refs)} refs)"
    err = (r.stderr or r.stdout or "no image path returned").strip()[-300:]
    return False, f"FAIL (agy, {elapsed}s): {err}"


def generate_hf(
    prompt,
    dst,
    model,
    aspect="16:9",
    res="1k",
    quality=None,
    refs=None,
    tag="",
    cost=False,
    max_cr="3",
):
    """Generate or price one image via Higgsfield (hfgen.mjs + hfresult.py)."""
    extra = ["--aspect_ratio", aspect]
    if res and model != "soul_cinematic":
        extra += ["--resolution", res]
    if quality and model == "gpt_image_2_6":
        extra += ["--quality", quality]
    for f in (refs or []):
        extra += ["--image-references", f]

    if cost:
        r = subprocess.run(
            ["node", HF, "cost", model, "--prompt", prompt, *extra],
            capture_output=True,
            text=True,
        )
        msg = ((r.stdout + r.stderr).strip().splitlines() or ["?"])[-1]
        return True, msg

    tmp = os.path.join(os.path.dirname(os.path.abspath(dst)), "_tmp_" + os.path.splitext(os.path.basename(dst))[0])
    os.makedirs(tmp, exist_ok=True)
    r = subprocess.run(
        ["node", HF, "create", model, "--prompt", prompt, *extra, "--yes", "--max", str(max_cr), "--out", tmp, "--tag", tag],
        capture_output=True,
        text=True,
    )
    sys.path.insert(0, HERE)
    from hfresult import fetch

    ok = fetch(tag, dst)
    shutil.rmtree(tmp, ignore_errors=True)
    if ok:
        return True, f"ok (hf:{model})"
    return False, f"FAIL (hf:{model}): {(r.stdout + r.stderr)[-300:]}"


def generate(
    prompt,
    dst,
    aspect="16:9",
    refs=None,
    backend=DEFAULT_BACKEND,
    model="seedream_5_5",
    res="2k",
    quality=None,
    tag="",
    slug="",
    project_dir=None,
    cost=False,
    max_cr="3",
    force=False,
    skip_quota_check=False,
    yes=False,
):
    """Unified entry point for all harness image scripts."""
    if backend == "agy":
        if cost:
            _, all_refs = resolve_tags(prompt, project_dir=project_dir, extra_refs=refs)
            return True, f"0.00 credits (agy, model unknown, {len(all_refs)} refs)"
        return generate_agy(
            prompt=prompt,
            dst=dst,
            aspect=aspect,
            refs=refs,
            tag=tag,
            slug=slug,
            project_dir=project_dir,
            force=force,
            skip_quota_check=skip_quota_check,
        )
    if backend == "gemini":
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import geminiimg
        gm = model if model.startswith("gemini") else geminiimg.DEFAULT_MODEL
        _, all_refs = resolve_tags(prompt, project_dir=project_dir, extra_refs=refs)
        bound, _ = resolve_tags(prompt, project_dir=project_dir, extra_refs=refs)
        return geminiimg.generate(bound, dst, model=gm, size=res.upper() if res else "2K", aspect=aspect, refs=all_refs, yes=yes, dry_run=cost, slug=slug)
    if backend == "hf":
        return generate_hf(
            prompt=prompt,
            dst=dst,
            model=model,
            aspect=aspect,
            res=res,
            quality=quality,
            refs=refs,
            tag=tag,
            cost=cost,
            max_cr=max_cr,
        )
    raise ValueError(f"Unknown backend '{backend}' (expected 'agy', 'gemini' or 'hf')")


def sync_cast(handle, source, element_id=""):
    """Cache a character sheet (local path or URL) into ideas/cast/<handle>_sheet.png."""
    cdir = os.path.join(REPO, "ideas", "cast")
    os.makedirs(cdir, exist_ok=True)
    dst = os.path.join(cdir, f"{handle}_sheet.png")
    if source.startswith("http://") or source.startswith("https://"):
        tmp = os.path.join(cdir, f"_dl_{handle}")
        urllib.request.urlretrieve(source, tmp)
        _save_as_target(tmp, dst)
        os.remove(tmp)
    else:
        if not os.path.exists(source):
            sys.exit(f"source not found: {source}")
        _save_as_target(source, dst)
    print(f"cached @{handle} -> {dst}")
    if element_id:
        print(f"element id: {element_id} (add to ideas/cast/CAST.md if new)")


def _main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    cmd = sys.argv[1]
    if cmd == "quota":
        u = parse_agy_usage()
        print(json.dumps({"five_hr": u["five_hr"], "weekly": u["weekly"]}, indent=2))
        return
    if cmd == "resolve":
        slug = sys.argv[2]
        prompt = sys.argv[3]
        pdir = os.path.join(REPO, "projects", slug)
        bound, refs = resolve_tags(prompt, project_dir=pdir)
        print("REFS:", json.dumps(refs, indent=2))
        print("\nPROMPT:\n" + bound)
        return
    if cmd == "sync-cast":
        handle, src = sys.argv[2], sys.argv[3]
        eid = sys.argv[sys.argv.index("--element-id") + 1] if "--element-id" in sys.argv else ""
        sync_cast(handle, src, eid)
        return
    if cmd == "gen":
        a = sys.argv[2:]
        prompt = a[a.index("--prompt") + 1]
        dst = a[a.index("--dst") + 1]
        aspect = a[a.index("--aspect") + 1] if "--aspect" in a else "16:9"
        backend = a[a.index("--backend") + 1] if "--backend" in a else DEFAULT_BACKEND
        slug = a[a.index("--slug") + 1] if "--slug" in a else ""
        model = a[a.index("--model") + 1] if "--model" in a else "seedream_5_5"
        cost = "--cost" in a
        force = "--force" in a
        yes = "--yes" in a
        res = a[a.index("--size") + 1] if "--size" in a else "2k"
        refs = [a[i + 1] for i, x in enumerate(a) if x == "--ref"]
        pdir = os.path.join(REPO, "projects", slug) if slug else None
        ok, msg = generate(
            prompt=prompt,
            dst=dst,
            aspect=aspect,
            refs=refs,
            backend=backend,
            model=model,
            slug=slug,
            project_dir=pdir,
            cost=cost,
            force=force,
            yes=yes,
            res=res,
            tag=f"{slug or 'ad-hoc'}:{os.path.basename(dst)}",
        )
        print(msg)
        sys.exit(0 if ok else 1)
    sys.exit(__doc__)


if __name__ == "__main__":
    _main()
