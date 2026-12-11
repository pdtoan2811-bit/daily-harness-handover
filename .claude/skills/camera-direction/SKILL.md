---
name: camera-direction
description: Plan camera, shot sizes, lens, movement, cut rhythm and long one-shots for ANY video idea (dialogue, tension, chase, horror, comedy, product, reveal, fight, montage, ads, explainers). Use before writing a shot list, take prompts or a story's camera plan, or when a shot "feels flat". Returns a compact timed plan from a tool; do NOT read the research docs.
---
# camera-direction: ask the tool, don't read the docs
The knowledge is data behind `tools/shotplan.py`. Every call returns 5-12 short lines. Never open `research/CAMERA-GRAMMAR.md` (41 KB) or `grammar.json` (34 KB) whole.

1. Decide in ONE line what the audience must know and feel in this beat.
2. Pick the type: `python3 -I tools/shotplan.py --find <feeling or scene words>` (max 8 lines) or `--list`.
3. Get the plan: `python3 -I tools/shotplan.py --type <scene> --duration <s> --brief` (scene recipes: dialogue, confrontation, chase, horror, comedy, reveal, duel, product, montage...) or `--template <key> --duration <s> --brief` (whole-video structure: pas, aida, bab, trailer, rule_of_three, micro_story...). Add `--mode oner` for ONE camera path (it lists the clip joins) or `--mode hybrid` (holds stay one shot).
4. Unknown word in the plan? `--card <word>` (e.g. `--card OTS`, `--card rack`, `--card 85-100mm`, `--card duel`). One card is about 100 tokens.
5. Write each shot's prompt as: size, angle, ONE lens in mm + its look, ONE camera move, depth of field, and what the person's body does. Never two moves in one shot.
6. Obey the tool's `check:` line = shotcheck's rules (avg shot <= 2.5 s, none > 4 s, at most 25% locked/still shots: give stills a slow push or drift). If you merge or edit shots by hand, verify them: `--check "0-3,3-5,..."`. On FLAG rerun with `--fit` (splits long holds until it passes; never relax the limit). A deliberate hold over 4 s needs a note in the brief.
7. Numbers marked `evidence inferred|mixed` are first drafts: test them on a real cut.
Example frames of every size/angle/move/lens (our own 3D engine): `research/camera-grammar/index.json`, grep a name, open ONE png. The engine cannot show depth of field, roll or dolly zoom: say them in words.
