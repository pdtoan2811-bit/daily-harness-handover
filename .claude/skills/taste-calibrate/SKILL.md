---
name: taste-calibrate
description: After onboarding, learn the receiver's taste by showing 3 free mini dailies in three directions and reading their picks and comments. Use on "calibrate", "tune the look", "I do not like this style", "make it feel like me", or right after onboard-harness. Max 3 rounds.
---

# taste-calibrate

Show, do not ask. Three free versions, they react, the numbers in `local/taste/taste.json` move. Cost: 0 credits (Hyperframes + real captures only). Needs `local/taste/taste.json` (else run `onboard-harness`).

## Round (max 3 in total, count them in history.jsonl)
1. Read `local/taste/taste.json` (niche, brand, no_go, look). Pick one real topic from `python3 -I tools/ideas.py top 3`; numbers must be real or labelled estimate.
2. Build the same story in 3 directions as 3 mini dailies with `python3 tools/daily.py <data.json> projects/<date>-cal<round>-<a|b|c>`:
   - **A calm / editorial**: slow dissolves, big type, cut about every 3 s. Limits try: `avg 3.0, max_shot 5.0, wps 2.4`.
   - **B punchy / fast**: hard cuts, short lines, cut about every 1.5 s. Limits try: `avg 1.8, max_shot 3.0, wps 3.0, first_max 1.0`.
   - **C documentary / real captures**: real page captures first, little decoration. Limits try: `avg 2.5, max_shot 4.0, insert_min 0.4`.
   Rounds 2 and 3 narrow around the previous pick (mix two, or push one further). Use their palette and `no_go`.
3. Open each for review: `python3 -I tools/review.py serve <slug>` for the cards, `python3 -I tools/studio.py <slug>` for comment mode (press C, click the video, type). Print the preview links. **END THE TURN.** No card in the same message.

## On their next message
1. Read what they did: `inbox/INBOX.md`, `projects/<slug>/reviews/comments.jsonl`, `projects/<slug>/gates.json` (approved or rejected, with notes), and their chat message.
2. Ask the pick card (AskUserQuestion): A, B, C, mix, none of these. Each option says what it changes in numbers, for example "B: cut every 1.8 s instead of 2.5 s, 3.0 words per second instead of 2.7". Recommend the one their comments favoured.
3. Apply to `taste.json`: `limits`, `motion` (`calm` for A and C, `punchy` for B), `look` (refs, palette, notes), `voice.do/dont` from their comments. Set `updated`.
4. Update `local/taste/profile.md` (one page, rewrite the changed paragraph).
5. Append to `local/taste/history.jsonl`: `{"date","what":"limits.avg 2.5->1.8; motion calm->punchy","why":"their words","evidence":"projects/<slug>/reviews/comments.jsonl"}`.
6. Show the before and after of the limits. Never relax a limit just to make a cut pass: the limits describe their taste, and a brief that fails them is fixed, not excused.

## Verify
`python3 -I tools/shotcheck.py <slug>` on the picked version; report the exit code under the new limits. If `tools/shotcheck.py` still uses fixed limits, say so and tell the owner, do not edit it.

## Stop
After round 3, or sooner when they say "this is it", stop and say the taste is set for now. `taste-evolve` refines it weekly. Spend stays 0; level changes only through `taste-evolve`.
