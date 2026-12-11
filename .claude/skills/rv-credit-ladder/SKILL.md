---
name: rv-credit-ladder
description: Quote-first, ledger-first credit discipline for Higgsfield video work - the R0-R5 rung ladder, Seedance 2.5 draft (480p) then finalize, Seedance 2.0 fast blocking, budget per project. Use before any generate_video / generate_image call, on "how much will this cost", "draft", "can I afford", "should I go to 1080p", or when planning a budget.
---

# rv-credit-ladder

The owner's rules override Higgsfield skills: **price first, ask with count + model + credits, then generate** (via `tools/hfgen.mjs --yes`, or MCP after explicit approval). Never "just try".

## Rungs (prices measured 2026-12-03, plan ultra; re-quote — they move)
| Rung | Model / setting | Price | Use for |
|---|---|---|---|
| R1 | image models (Soul Cinema faces/rooms, Seedream 5.5 objects/edits/storyboards, GPT Image) | quote with `estimate_image_cost` | sheets, plates, keyframe stills, repairs |
| ~~R2~~ | RETIRED (owner, 2026-12-05: "why keep asking for seedance 2.0 when we need seedance draft 2.5"). Never quote or offer `seedance_2_0`; takes start at R3. | — | — |
| R3 | `seedance_2_5`, `draft: true`, 480p | **3 cr/s** (30 s = 90) | acting, props, continuity, audio |
| R4 | `seedance_2_5`, `draft_job_id`, 720p / 1080p | **7 / 16 cr/s** (30 s 1080p = 480) | final of a chosen draft only |
| — | 4k | 28 cr/s | only if explicitly required |
`generate_audio` costs nothing extra: leave on and judge sound. `count`: ≤ 2 in drafts.

## Procedure per spend
1. `estimate_video_cost` / `estimate_image_cost` with the exact params → note credits.
2. `python3 tools/ledger.py add --rung R3 --scene bathroom --desc "..." --est 90 --change "one change: ..."` (writes `projects/<slug>/ledger.csv`; refuses if the rung's pre-conditions aren't met, e.g. no gate file for R3+).
3. Ask the owner (AskUserQuestion: count, model, credits, balance after). Recommended option first.
4. Generate, wait, log actual (`ledger.py close --id N --job <job_id> --verdict keep|partial|fail --failure F13`).
5. `rv-take-review`.

## Candidate rule (stills too)
**Price-aware candidates:** images ≤ 0.25 cr (Soul Cinema 0.12): batch 4, pick best. Images ≥ 1 cr (Seedream 1.5, Nano Banana 2+) and all video: **1 candidate by default** for storyboard sheets, plates, props and keyframes. Add candidates only after a failed QC check, one named change per retry (same discipline as video). Cheap per image ≠ cheap overall: every extra candidate costs review attention and tokens and teaches nothing if you don't know what you're testing. Fictional-hero look selection is the one exception (max 3, once). Log candidate count in the ledger.

## Go-up rules
- Takes start at R3 (Seedance 2.5 draft 480p); the camera path is checked on the storyboard + behaviour sheets, not a 2.0 pass. R3→R4 only for shots on the keep-list, with no known defect.
- **Same defect twice at the same rung → stop and diagnose** (reference or prompt), don't batch more. (His v2v rule: same defect in all four batches = not a luck problem.)
- **One change per attempt**; log it.
- Never explore at R4. If a final disappoints, the defect should have been visible at R3 — post-mortem it.
- Finalize **only keeper shots** where possible; consider shorter regenerations of the shot (4 s minimum) instead of re-rendering a 30 s take for one bad shot, then cut.
- Draft IDs expire (Higgsfield: 7 days). Finalize within the window or lose the option.

## Budgets (guide)
- Calibration spot (15–20 s, one scene): ~700–900 cr all-in.
- 50 s, 3 scenes: ~2,700 cr (R1 350, R2 150, R3 760, R4 1,010 at 1080p, reserve 450); his run: 5,800.
- Keep a **20 % reserve**; stop and re-plan at 80 % of budget.

- **Group A alone first** (measured 2026-12-04: a v1 take recipe burned 87 cr across all groups before anyone looked): generate ONE take group, the owner looks, then the rest.
- **Rung V (voice/music):** ElevenLabs characters are a spend too: ledger them and cap them per short (target about 1,500–2,000 characters; one early short used about 11,900 for 739 shipped).

## Open measurements (record results as lessons)
E0 draft→final fidelity and finalize price; E1 2.0-fast vs 2.5 predictiveness; E2 mechanism/text visible at 480p; E3 keyframes vs refs-only take count.
