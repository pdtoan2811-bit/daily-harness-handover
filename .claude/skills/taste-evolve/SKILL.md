---
name: taste-evolve
description: Weekly or after every 5 posted dailies, turn the receiver's corrections into at most 5 proposed taste changes, apply only the ones they tick, and propose the next power level when earned. Use on "evolve", "weekly review", "what have you learned about me", "update my taste", or when 5 dailies have shipped since the last history.jsonl entry.
---

# taste-evolve

Learn from what they corrected, not from what we guess. Every change has evidence and a before and after value. Read-only until they tick something.

## 1. Gather (cap output with tail/head)
- `local/taste/taste.json`, `local/taste/profile.md`, last 10 lines of `local/taste/history.jsonl`.
- Rejections and notes: `projects/*/gates.json` (state rejected, `--note` text) since the last history date.
- Comments: `projects/*/reviews/comments.jsonl` and `inbox/INBOX.md`.
- Lessons: `LESSONS-local` lines if the file exists (`grep -c` first, then the newest 30).
- Results: `ideas/backlog.csv` scores and views (`python3 -I tools/ideas.py top 10`), if present.
Count posted dailies since the last evolve. If fewer than 5 and not a week old, say so and stop.

## 2. Cluster
Group the corrections by cause (pace, length of lines, look, voice, topic, no-go). Ignore one-off notes. Keep the **five** most repeated or most costly. For each, write one line: change, key in taste.json or profile.md, before -> after, evidence path (file:line or count, "3 of 5 rejections said 'too slow'").

## 3. One card, one multiSelect
Single AskUserQuestion with multiSelect: one option per proposed change, label "limits.avg 2.5 -> 2.0", description = evidence and consequence in plain words ("every cut about half a second faster; briefs with long shots will fail shotcheck until shortened"). Recommended ones first. Show a preview before this card if the change is visual: render a free sample, give the link, end the turn, ask on the next message.

## 4. Apply only the ticked ones
- Edit `local/taste/taste.json` (set `updated`) and the matching paragraph of `profile.md`.
- Append one `history.jsonl` line per applied change: `{"date","what","why","evidence"}`. Unticked ones are logged as `"what":"declined: ..."` so they are not proposed again for 4 weeks.
- Limits changes are the receiver's taste, not a way to pass a gate. Never loosen a limit because a brief failed; fix the brief.

## 5. Power levels (never auto-unlock)
Levels: 0 free Hyperframes + captures, 1 + AI stills (`tools/imggen.py`), 2 + AI takes (`tools/takegen.py`, credit ladder, ledger gates), 3 + 3D vref + hologram VFX.
Propose the next level only when the last 5 posted dailies passed their gates with no rework (no rejected stage, no re-take) **and** `providers` has a key for it (level 1: gemini or agy or higgsfield; level 2: higgsfield; level 3: higgsfield plus the cv and rembg envs per `python3 -I tools/doctor.py --extras` (Blender is optional; kit3d needs none)). Put it on a second card: unlock level N, stay at level N-1, with the consequence (which tools become allowed and what they can cost). Unlocking sets `level` in taste.json and logs history. Any spend still needs: quote, `python3 tools/ledger.py add`, their explicit approval of count, model and credits, inside `spend_cap_credits`.

## 6. Report
What was proposed, what was applied, new values, next review date. If nothing needs changing, say "no change" and log it.
