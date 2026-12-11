# Handover: start here

You received a short-video harness: a Hub (control room), eight gated stages, free tools by default. Nothing here spends credits until you approve it.

## First 10 minutes
1. `bash bootstrap.sh` (once; the comment-mode Studio build is optional and takes 5-10 min and about 1 GB).
2. Open Claude Code in this folder and say: **onboard me**. It asks what you want to make (a daily short, a short film, an ad) and writes `local/`.
3. `python3 -I tools/hub.py serve`, then open http://127.0.0.1:8780. Click **+ New project**.
4. Each stage ends with a card for you: read it, approve or ask for changes. The agent never approves for you.

## What is in the box
| You want | Where |
|---|---|
| The daily loop and the quality bar | `PLAN.md`, `STANDARDS.md` |
| The control room (stages, needs-you queue, documents, media, comments, spend) | `tools/hub.py`, skill `harness-hub` |
| Rules the agent follows | `CLAUDE.md`, `LESSONS-CORE.md` (`python3 -I tools/lessons.py core`) |
| What every tool does | `MAP.md` |
| Your private settings (never committed) | `local/`, `.env` |

## When something breaks: paste this to your agent
```
Something is not working. Use the harness-doctor skill. Run `python3 -I tools/doctor.py`, fix each FAIL
by the skill's rules (only local/, .env, ~/.daily-harness, and state files the doctor can reset; keep a copy
of anything you change; never touch approvals, the ledger or my keys; never spend credits). Re-run the doctor
until it has no FAIL, stop after 3 tries on the same one, then tell me in one line per fix what changed
and what is left for me.
```
What it can repair by itself: missing folders and venvs, the Studio build, a half-written `steps/requests/hub.json` (a copy is kept as `*.broken`). What it will not: approvals (`gates.json`), credits, keys.

## If you need help
Run `python3 -I tools/doctor.py 2>&1 | tail -60 > local/doctor-report.txt`, check the file for anything private, and send only that file.

## Known limits
- The Studio loads Google Fonts on first open, so it needs internet once.
- The Edit stage shows nothing until `edit/final*.mp4` or `edit/edl.md` exists.
- Wide tables scroll sideways; the narrow phone layout is not tested.
- Paid generation is off at level 0; read `README.md` "Power levels" before turning it on.
