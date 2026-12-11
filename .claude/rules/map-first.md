# Find things cheaply (always on, 6 lines)
- Start from `MAP.md` (generated, about 2.4k tokens): folders, skills, tools, research docs, projects. Then open ONE file. Regenerate: `python3 -I tools/mapgen.py`.
- Never read `LESSONS.md` (134 KB) whole: rules in force = `python3 -I tools/lessons.py core [section word]` (LESSONS-CORE.md); evidence = `find <words>`, `show <line>`.
- Camera, shots, lens, cut rhythm, long takes: load skill `camera-direction` (calls `tools/shotplan.py --brief`); never read `research/CAMERA-GRAMMAR.md` whole.
- Tools: `MAP.md` says what each does. Only tools WITHOUT the `(!help)` tag handle `--help`; the rest run their action on any argument (a past `--help` ran a real push), so read `head -20 tools/<name>.py` instead.
- Changed CLAUDE.md, a rule, a skill or a tool? `python3 -I tools/harnesscheck.py` must PASS (budgets, links, MAP, lessons).
