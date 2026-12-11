---
name: harness-hub
description: The Project Hub - where the owner sees every project, its stages, what you are doing, and approves. Load whenever you start, continue or finish work on a project's stage, need credits or to publish (ask), or the owner says "what's the status", "where are we", "new project", "what's waiting", "approve", "hub". Production only: no calendar, no bookings.
---

# Project Hub (the owner's control room)

The Hub is a web page (`python3 -I tools/hub.py serve`, http://127.0.0.1:8780) over `projects/<slug>/`. It reads the files and
stores only intent: `gates.json` (stage approvals), `steps.json` (what you are doing), `requests.json` (asks), `ledger.csv` (credits).
You talk to it with `python3 -I tools/hubctl.py` (no server needed). The owner talks to it by clicking.

Stages, in order: topic -> script -> prompts -> moodboard -> 3d -> assets -> takes -> edit. Each ends at a gate the owner approves.

## Commands (you)
| Need | Command |
|---|---|
| Every project and what is next | `hubctl.py list` |
| One project in full | `hubctl.py show SLUG` |
| Find a project | `hubctl.py find WORDS` |
| Start a project | `hubctl.py new "Title" [--idea ID]` |
| Mark your work (so the Hub shows where it really is) | `hubctl.py step SLUG KEY doing --label "Writing the story" --stage topic`, then `... done` |
| Blocked or waiting on the owner | `hubctl.py step SLUG KEY blocked --note "needs the product photos"` |
| Ask for credits or to publish | `hubctl.py ask SLUG "3 takes" --gate credits --cost "3 x Seedance draft, about 50 credits"` then STOP |
| See what is pending | `hubctl.py requests` |

## Rules
- **Never approve for the owner.** There is no approve command here on purpose; approving, declining and launching are clicks in the Hub page.
  When you finish a stage's files, mark the step done, say "stage X is ready: review it in the Hub", and stop. Their click arrives as a `[Hub] ...` message
  in the inbox: that is your cue for the next stage.
- **Money and publish go through `ask`**, with the cost in plain words (count, model, credits). After the owner approves, still quote with `hfgen cost`, then `tools/ledger.py add`, then run. A credits/publish step cannot be marked doing/done by you.
- **Mark steps as you work**, one at a time; keep labels short and human ("Cutting the takes", not "run autocut.py").
- **Changes requested** (`[Hub] ... asked for CHANGES on stage ...`): revise only that stage, re-run its checks (`storycheck`, `shotcheck`, `dialcheck`, `preflight`, ...), mark steps, stop for review. Later stages were reset by the gate.
- **Before redo or cancel:** `hubctl.py show SLUG` first and say what will be reset.
- Read the inbox (`inbox/INBOX.md`) at the start of a session: comments from the Studio and decisions from the Hub land there.
- Use the owner's words with them: "waiting for you", "approved", "asked for changes", not file names or gate internals.

## Starting a session
1. `hubctl.py list`. 2. Read the newest `inbox/INBOX.md` entries. 3. Pick the project with a `[Hub]` cue or the one the owner names, `show` it, continue at its first unapproved stage.
