# Daily short harness

Make one postable short video **every day**: zero or near-zero credits, speed over polish, a scored *bench of ideas* to pick from.
Read `PLAN.md` (the daily loop), `STANDARDS.md` (quality bar), then grep `LESSONS.md` (never read it whole).

## First run
- `python3 -I tools/doctor.py` checks the machine (venvs, keys, studio, inbox) and says what is missing.
- `local/` is per-person and gitignored: `local/harness.toml` (paths, ports), `local/brand/brand.json` (name, domain, say_as, accent, caption),
  `local/taste/taste.json` (limits, look), keys in `.env`. Defaults are neutral (brand "Acme"). Never hard-code a brand, person or path in a tool: use `tools/hconf.py`.
- The onboard skill (`.claude/skills/onboard-harness`) interviews you and writes `local/`.

## Non-negotiables
- Default spend is **0 credits** (Hyperframes + real captures, `tools/daily.py`). Any paid generation: quote, then `tools/ledger.py add`, then the owner approves count, model, credits. Footage hooks only after a daily has shipped once at 0 cr.
- Numbers, quotes, results are real and sourced, or labelled estimate. No minors' products or faces.
- Look first, ask second: post the preview link, end the turn, then ask for the pick.
- Calm motion only: dissolves and eased settles (see `research/SYNTHESIS.md`).

## Every lesson gets a tag
When a session learns or changes something, add ONE line to `LESSONS.md`: `- YYYY-MM-DD [both|daily] lesson - why/evidence`.
`[both]` = general engine knowledge, `[daily]` = this daily-short workflow. Rules in force: `python3 -I tools/lessons.py core [word]`.

## Workflow v2: gated and reviewed (stages: script, prompts, moodboard, assets, takes, edit)
- `python3 -I tools/shotcheck.py <slug>`: the cut must pass (avg shot <=2.5 s, none >4 s, real-page cuts >=25 %, <=2.7 words/s, every spoken number in "Facts allowed", only the brand domain on screen) before the script can be approved. Limits can be tuned in `local/taste/taste.json` under `limits`; never relax one just to pass, fix the brief.
- `tools/gate.py` holds approvals; `tools/ledger.py add` refuses spend until the stage before it is approved. An empty stage cannot be approved.
- `python3 -I tools/review.py serve <slug>` opens the review page (http://127.0.0.1:8770). The owner reads rendered cards and tables, never raw markdown. Approve / Request-changes and Studio comments go to the **inbox**.
- The inbox: `python3 -I tools/inbox.py serve` collects those clicks and comments into `inbox/INBOX.md` and `projects/<slug>/reviews/comments.jsonl`. Tell your agent "act on the inbox"; it is the cue for the next stage.
- Before quoting an image model, list the models and read the previous ledger.

## Find things cheaply (map-first)
- Start from `MAP.md` (generated; `python3 -I tools/mapgen.py`): folders, skills, tools, research, projects. Then open ONE file.
- Camera, shots, lens, cut rhythm: load skill `camera-direction`; never read `research/CAMERA-GRAMMAR.md` whole.
- Tools tagged `(!help)` in `MAP.md` run their action on any argument: read `head -20 tools/<name>.py` instead of `--help`.
- Changed this file, a rule, a skill or a tool? `python3 -I tools/harnesscheck.py` must PASS (budgets, links, MAP, lessons, portability).

## Layout
`ideas/` backlog + bench · `projects/<date>-<slug>/` one folder per post · `templates/daily-short` · `tools/` · `kit3d/` blockout stage · `facts/` what scripts may claim · `.claude/skills/` · `research/` (never edit `raw/` or `author-skills/`) · `local/` yours, ignored by git.
- The Project Hub (`python3 -I tools/hub.py serve`, http://127.0.0.1:8780) is the owner's control room: stages, approvals, requests, spend. Use skill `harness-hub` and `tools/hubctl.py` to mark steps and `ask` for credits/publish; you never approve (the owner's click arrives as a `[Hub] ...` message in `inbox/INBOX.md`).
