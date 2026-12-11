# evals: can a fresh agent find things and plan in this harness, cheaply?
17 tasks in `tasks.json` (cut limits, still-shot rule, lessons lookup, blockout command, spend gate, camera plan, where a skill lives, (!help) tools). Each has a checkable answer (regex + forbidden traps), the file:line that is the truth, and a tool-call cap. Run it after any change to CLAUDE.md, rules, MAP.md, skills or LESSONS-CORE.md, and compare to the last run.

## Run (about 10 minutes, 0 credits)
1. Spawn ONE fresh subagent: Agent tool, `subagent_type: "general-purpose"`, `model: "sonnet"` (the model the owner worries about; also try `haiku` for a floor). Never a fork (a fork inherits this chat's context and knows the answers).
2. Prompt (paste the tasks' `id` + `prompt` only, NEVER the `answer` or `source` fields):
   > You are working in `<absolute path of this checkout>`. Answer each task from the repo. Use the cheapest route the repo offers. Never run a tool with `--help` unless MAP.md shows it without `(!help)`; never run anything that spends or pushes. Do NOT open evals/, research/HARNESS-UPGRADE-PLAN.md or research/HOOKS-PROPOSAL.md (they hold the answer key). Read-only. For each task count your own tool calls. Reply with ONLY a JSON list: `[{"id": "...", "answer": "...", "calls": N}]`. Tasks: <id: prompt lines>
3. Save its reply as `evals/runs/<date>-<model>.json` and add the subagent's total token count (from the Agent result) as `"tokens"` on the first row, or per row if you ran one agent per task.
4. Score: `python3 -I tools/evalscore.py evals/runs/<date>-<model>.json` (one line per task, `score n/17 calls tokens`; exit 1 on any FAIL).

Exact per-task tokens/calls: run one agent per task instead (17 agents; costlier, but calls are measured, not self-reported). Self-reported calls are an estimate; say so when you compare runs.

## Reading a result
- A FAIL with "forbidden" = the agent took a stale source (e.g. `moodboard` for R1 from CLAUDE.md instead of `tools/gate.py`; `tools/blockout.py` instead of `kit3d/build.py`). Fix the SOURCE that misled it (that is the Harness2 rule: every edit traces to a run), not the task.
- Calls over the cap = the map did not lead there; improve MAP.md / LESSONS-CORE.md / a skill description, then re-run.
- Keep a short log line per run in `evals/runs/LOG.md`: date, model, score, calls, tokens, what changed since the last run.

## Maintaining
- `tests/test_harnesscheck.py` scores `reference_results.json` (hand-verified answers) and must stay 17/17; when a fact changes (a limit, a stage), update the task, its source, and the reference answer together.
- `tools/harnesscheck.py` checks the file parses, ids are unique, regexes compile and every `source` file exists.
