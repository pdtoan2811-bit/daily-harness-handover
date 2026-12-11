# daily_AI_realism_video_v1 — plan
**Goal:** post one short a day in the proven format (data-led 9:16, ~16–38 s: hook → real numbers/receipts → payoff → end card). Cheap to make, so the bottleneck becomes *which idea*, and the harness's job is to **bench ideas** and keep the loop under ~1 h.

## The daily loop (target ≤ 60 min, 0 credits)
1. **Pick** — `python3 tools/ideas.py top` shows the bench ranked. Take #1 unless the owner overrides.
2. **Source** — real data + real captures only (screenshots of the real product, page, app or source into `projects/<date>-<slug>/img`). Estimates labelled.
3. **Build** — fill the data JSON (`templates/daily-short/example/*.json`), `python3 tools/daily.py data.json projects/<date>-<slug>`.
4. **Look** — preview at full size, judge against `LESSONS.md` aesthetic rules. Fix one thing at a time.
5. **Post + record** — add result to the idea's row (`python3 tools/ideas.py done <id> --views N --note ...`), add a tagged line to `LESSONS.md`.

## Idea families (neutral starting points; onboarding replaces the bench rows with ideas from what YOU want to make)
| Family | Example angle | Cost class |
|---|---|---|
| Receipts / data | "What this real number or example looks like, with the source on screen" (the shipped template is one example of this family) | 0 cr |
| Solving a problem | one problem your audience has → the fix on screen, before/after | 0 cr |
| Realism video | a 5–8 s photoreal Seedance beat as the hook, then data | ≤ 30 cr, ledgered |
| Short story / film | a one-premise mini story (hook, turn, payoff) with 1-2 invented characters; AI takes only after the 0-credit script + animatic pass | ≤ 30 cr, ledgered |
| Behind the build | what the harness caught this week (failure of the day) | 0 cr |

## Scoring (0–5 each; `tools/ideas.py` sums with weights)
**Hook** (would you stop scrolling) ×2 · **Proof** (real data/capture available today) ×2 · **Effort** (5 = under 1 h) ×1 · **Fit** (the brand/the owner's story) ×1 · **Novelty** (not a repeat of the last 5 posts) ×1.
Cost over 0 credits caps Effort at 3. After posting, log views so the weights can be re-tuned from evidence, not taste.

## Ladder for the rare footage hook
Inherited from realism: R0 text → R1 still → R3 Seedance 2.5 draft 480p (R2 / Seedance 2.0 retired, 2026-12-05). A daily never goes to R4 finalize; if a hook deserves 1080p it graduates to a realism project.

## Open
Audio (VO/music/SFX not started) · a footage-hook template · auto-capture of source images · post-performance log feeding the weights.
