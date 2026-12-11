# Editing the realism studio (review page, gates, autocut) in plain language

Real files: `tools/review.py` (the owner's review page), `tools/gate.py` (stage approvals), `tools/autocut.py` (cut takes to the brief's timing, build the Hyperframes cut), `tools/studio.py` (Hyperframes Studio with comment mode). Run from the repo root, always `python3 -I`. Project state: `projects/<slug>/` (`gates.json`, `story.md`, `edit/`, `reviews/comments.jsonl`). Coded inserts are a different file set: `templates/inserts-lens-lift/EDITS.md`.

| He says | You change |
|---|---|
| "show me the review page" | `python3 -I tools/review.py serve <slug> [--port 8770]`, started as a systemd user unit (`systemd-run --user`; nohup/setsid die between turns); end every turn with the link |
| "approve / unapprove a stage" | `tools/gate.py` (stages in order: topic, script, prompts, moodboard, 3d, assets, takes, edit). Only the owner approves; each approval unlocks the next spend |
| "skip the 3D stage for this film" | an empty file `projects/<slug>/.no3d` (older projects are auto-approved) |
| "change what a stage says it needs / the next-step text" | the `NEXT`, `UNLOCK`, `STAGES` dicts at the top of `review.py` |
| "recut the film" | `python3 -I tools/autocut.py <slug>` (the CUT; `--full` only when told) then `python3 -I tools/studio.py <slug> [--port 3015] [--stop]` for the preview with comment mode (comments return as a chat turn bound in `session.json`) |
| "preview the 3D animatic" | `python3 -I tools/studio.py <slug> --dir hf_animatic --port 3016` |
| "a shot keeps its planned length" | autocut keeps the planned-length window with the MOST motion per segment; a short segment uses `takes/fix/shot_<n>.mp4` if present (no frozen holds). Window rules are not exposed as flags (needs code change) |
| "the review page look" | `tools/review-assets/` (core.css, flat pack); light ground |

## Rules that still bind
- Nothing is drawn or spent before the topic is approved; spend rungs: moodboard M, assets R1, takes R2 to R4 (Seedance 2.5 DRAFT 480p first; never Seedance 2.0).
- Review server via systemd-run; always give the review link at the end of a turn.
- Never `--full` autocut or render unless asked; no one-frame flashes at insert edges (`flashscan.py`).
