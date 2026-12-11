---
name: rv-take-review
description: Review a generated Seedance take shot by shot (with sound) against the shot plan and failure catalog, decide keep/fix/regenerate per shot, repair locally, and produce the edit list. Use after every generation, on "review this take", "what's wrong with this", "which shots to keep", "make the edit list".
---

# rv-take-review

His rule: review the **whole take, with sound**, before generating again; even a failed take has a usable moment. Watching costs nothing.

## How to review a take
1. Get the video (job id → `show_generation_by_ids` or download), grab frames at each planned cut boundary and mid-shot: `tools/lastframe.sh <video> --every 1` (ffmpeg). Look at frames at viewport size, never fullPage.
2. Fill `projects/<slug>/reviews/<scene>-take<N>.md` from `templates/review.md` — one row per planned shot:

| Shot | Planned (start→end state) | Got | Identity | Props | Light/Colour | Camera | Acting | Audio | Failure IDs | Verdict |
Verdict ∈ `KEEP` (use as is) · `KEEP-TRIM` (use t1–t2) · `FIX-LOCAL` (frame repair) · `REDO` (regenerate that shot) · `DROP`.

3. Checks that cost him credits, every time: teeth glow/exposure (F06); skin plastic in CU (F03/F29); prop size/texture/state drift (F07); mechanism behaves right (F09, F28); text stays stable (F10); directions & handedness (F13); screen direction & motion continuity at cuts (F16); eyelines (F20); end state matches next start (F25); transformation happened only across the cut (F15); packshot readable and static (F11/F12); audio: no music, sounds sync to visible action (F23).
4. **Diagnose by cause before acting**: identity/prop wrong in every take → reference problem; one-off → luck; action order wrong → prompt; text/detail wrong → frame repair.

## Decide the next move (cheapest first)
- Local detail wrong → frame grab, image-edit that detail only, attach as reference bound to seconds (rv-seedance-timeline § Fixing a take).
- One shot wrong, rest good → regenerate only that shot at R3 (≥ 4 s) or use `video_extension`/region edit; do not redo the 30 s.
- Systematic → back to rv-slop-gate; fix reference/prompt; one change.
- All good enough → mark keepers, R4 finalize keepers only.

- Never pad or stretch a short Seedance shot (wan stretch, freeze, zoom): give the line a coded insert or another labelled shot (weave-film 2b).

## Edit list (`projects/<slug>/edl.md`)
Ordered list: `scene / take / shot / in–out seconds / note`, picks across takes by shot, with continuity check at each join (clothing, prop state, light, screen direction, motion direction). Music, titles, final packshot text added in post (not generated).

## Log
After review, `ledger.py close` with verdict and failure IDs; append a post-mortem line for any new failure (rv-slop-gate § After a bad take).

## Listen before you look (the owner 2026-12-05: "the dialogue is really weird")
First step of every take review: `python3 -I tools/transcribe.py <slug> <take>.mp4 --prompt prompts/g_X.md` (free, local faster-whisper). It flags RUN-ON (<0.6 s between speakers), LATE/EARLY (a line >0.6 s off its scripted second, so it lands in the wrong shot), FAST (>3.2 words/s), MISSING and CHANGED lines. A take that fails here goes back to timing before the owner sees it.

