---
name: harness-doctor
description: Diagnose and repair this harness on the receiver's machine. Use on first run and on "it does not work", error, missing key, port in use, studio will not open.
---

# harness-doctor

One job: get `python3 -I tools/doctor.py` to PASS, explaining each fix in one line.

## Loop
1. Run `python3 -I tools/doctor.py 2>&1 | tail -40`. It prints PASS, WARN and FAIL lines. Read them; do not guess.
2. Fix FAIL first, then WARN that blocks what they want to do today. Fix in this order:
   1. **python / node / ffmpeg**: versions and PATH. Say the install command for their OS (brew, apt, winget), run it only after a card: install now, show me the command, skip.
   2. **.env keys**: a missing key means `.env` lacks a line. Copy `.env.example` to `.env` if absent, then tell them which names to fill (names only). Never print, echo, log or paste a secret value. Check presence with `grep -c '^NAME=' .env`, not by reading the value. They type keys into the file themselves.
   3. **venvs** under `~/.daily-harness/venvs` (asr, cv, rembg, song): `python3 -I tools/doctor.py --fix` recreates them. Run it, read the result.
   4. **studio fork build** (`[studio] cli` in `local/harness.toml`, default `~/.daily-harness/studio-fork`): `--fix` rebuilds it. If the build fails, show the last 15 lines of the error only.
   5. **project state files** (a Hub page is blank or an action fails): the doctor names the file. `--fix` resets `steps.json`, `requests.json`, `hub.json` and keeps the broken copy as `*.broken`. `gates.json` holds approvals and is never reset: restore it with `git checkout -- projects/<slug>/gates.json` or ask the owner to re-approve in the Hub.
   6. **Hub not loading**: `python3 -I tools/hub.py serve` (port 8780). If the page is stale after an update, hard-reload; if the port is taken by something else, run it with `--port`. Studio or review links that go nowhere: the printed `PORT=` line is the real port, not 3015.
   7. **inbox and ports**: `[comments] inbox_port` (default 3055) and the studio ports. A port in use: find the process (`lsof -i :PORT`), say what it is, and change the port in `local/harness.toml` rather than killing something they did not start.
3. After each fix state it in one line: "Fixed: <what>, because <why>."
4. Re-run the doctor. Repeat until no FAIL. Stop after 3 loops on the same failure.

## Self-healing contract
The loop is: detect (doctor) -> repair only what is safe and reversible -> re-run -> report. A repair keeps a copy of what it changed (`*.broken`, `.bak`), never touches approvals, ledger rows or `.env` values, and never spends credits. Anything outside that list is reported to the owner as one line with the exact command, not fixed silently.

## Rules
- 0 credits. Doctor and fixes never call a paid provider. If a check wants a live API call, ask first and quote it.
- Only edit `local/`, `.env`, `~/.daily-harness`. Do not edit files under `tools/` or `.claude/` to make a check pass.
- Never relax a limit or skip a check to get a green result.
- Do not run any `tools/*.py` with `--help` unless MAP.md shows it handles it. Read `head -20` instead.

## Escalate
If it still fails after 3 loops, or the failure is in `tools/`, send the owner **the doctor output only**:
`python3 -I tools/doctor.py 2>&1 | tail -60 > local/doctor-report.txt`
Check the file for keys or personal paths you would not want sent (the doctor should not print secrets; confirm), then tell them to send that one file. Nothing else from `local/`.

## Finish
Report: PASS/WARN/FAIL counts before and after, what was fixed, what is left and who acts. If they were onboarding, hand back to skill `onboard-harness`.
