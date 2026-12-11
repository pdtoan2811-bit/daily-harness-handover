---
name: onboard-harness
description: Day-0 setup interview for a new owner: what you make, brand, providers, look, pace, no-gos; writes local/taste/taste.json. Use on first run, "set me up", "onboard me", or when taste.json is missing.
---

# onboard-harness

About 15 minutes, 3 short rounds. Every question goes through **AskUserQuestion** (tappable options, recommended first, the consequence written in each option). Never a numbered list in prose. Spend stays at 0 credits the whole time.

## Before round 1
1. If `local/` is missing: `cp -r local.example local` (never overwrite existing files). `local/` is gitignored and per person.
2. If `local/taste/taste.json` already exists, read it, say what is in it, and ask whether to resume, edit one part, or start over (keep a copy as `taste.json.bak`).
3. Run `python3 -I tools/doctor.py`. FAIL lines: load skill `harness-doctor` first, then come back.

## Round 1: who (one card per question, max 4 questions)
- Name; **what they want to make** (card, multiSelect: short film or story / data or "receipts" explainer / product or app promo / educational explainer / comedy or skit / other; store in `format`); the subject or world in one phrase (store in `niche`: a topic, a genre or a story premise, not necessarily a business); who watches, one phrase (or "just me"); language. Do not assume a business, a product or an audience to sell to.
- Channels: tiktok, reels, shorts (multiSelect). Recommended: the one they post on today.
- Free-text answers use the card's "Other" option. Do not ask for more than these.

## Round 2: brand, providers, spend
- Brand: name, domain, how it is pronounced (`say_as`, for the voice). Write `local/brand/brand.json` and mirror it in taste.json `brand`.
- Providers they own (multiSelect): higgsfield, gemini, elevenlabs, agy. Set `providers`. Keys go in `.env` (see `.env.example`); never ask them to paste a key into chat, never print one.
- Monthly spend cap in credits: 0 (recommended: ship free first), 200, 1000, other. Set `spend_cap_credits`. Cap 0 means: quote, ledger line, then ask each time.

## Round 3: look, pace, no-go
- **Look, show first.** Build 3 free palette + type boards from `templates/` and the design kit (`local/design-kit` if present): one calm, one bold, one plain. Use `python3 tools/daily.py` on a sample data file only if it runs at 0 credits. If boards cannot be built, ask for 3 reference links instead. Open the previews, **end the turn**, and ask the pick card on their next message. Save the pick in `look` (refs, palette hex values, notes).
- **Pace card:** calm (recommended for a first week) or punchy. Write `motion` and `limits`:
  - calm: `avg 2.5, max_shot 4.0, wps 2.7, first_max 1.5` (the house default)
  - punchy: `avg 1.8, max_shot 3.0, wps 3.0, first_max 1.0`
  Each option on the card states these numbers in plain words ("a cut about every 2.5 seconds").
- **No-go list:** ask once (topics, faces, brands, words, colours). Always add: no minors, no unsourced numbers. Write `no_go`.

## Write
- `local/taste/taste.json` per the contract: owner_name, format, niche (subject/genre/premise), audience, language, channels, level 0, brand, providers, spend_cap_credits, limits, motion, look, voice (tone from their words; do/dont empty is fine), no_go, updated (today).
- `local/taste/profile.md`: one page, plain words: who they are, what they make, the look, the pace, the no-gos.
- Append one line to `local/taste/history.jsonl`: `{"date","what":"onboarding","why","evidence":"local/taste/taste.json"}`.
- Set `local/harness.toml [profile] name`.
- Power level stays **0**. Offer level 1 (AI stills) only if `providers` has a matching key, and only after their first daily ships. Never unlock a level without a provider.

## Verify (do not say "done" before this)
1. `python3 -I tools/doctor.py` ends with no FAIL.
2. Validate JSON: `python3 -c "import json;d=json.load(open('local/taste/taste.json'));print(sorted(d))"` and show the keys.
3. If a sample project exists, run `python3 -I tools/shotcheck.py <slug>` and report the exit code against their new limits. Otherwise show the diff of taste.json against `local.example/taste/taste.json`.

## Seed the bench (so suggestions fit THEM, not the sample)
The shipped `ideas/backlog.csv` rows are neutral placeholders. Using format + subject + audience from round 1 (a story format gets premises, characters and twists; a data format gets sourced numbers), write 5 real ideas with `python3 -I tools/ideas.py add --title .. --family .. --hook .. --proof_source .. --cost_cr 0 --hook_s N --proof_s N --effort_s N --fit_s N --novelty_s N` (0-credit only; proof must be something they can really capture or source). Then mark the 3 placeholder rows `done`-style out of the ranking: edit their status to `retired` in `ideas/backlog.csv`. Never propose the placeholder rows as the first daily.

## Finish
Run `python3 -I tools/ideas.py top 3` (their seeded ideas only) and propose the best 0-credit idea as the first daily (`tools/daily.py`). Put it on a card: make it now, pick another, later. Then suggest skill `taste-calibrate` as the next step. Report: done / what was written / next action for them.

## Last step
Start the Project Hub for them (`python3 -I tools/hub.py serve`, http://127.0.0.1:8780), tell them it is where they will approve each stage, and hand over to the `harness-hub` skill for the first project.
