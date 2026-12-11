# STANDARDS — the standing defaults (read this FIRST; paste it into every worker brief)
Digest of LESSONS.md (287 lines) as of 2026-12-09. If a line here and LESSONS disagree, LESSONS (newest date) wins; fix this file. Every line cites its source so you can verify, not trust.

## Pipeline
- Stages: topic → script → prompts → moodboard → 3d → assets → takes → edit. Approval = the owner's Studio click only; never run `gate.py approve/reject` (LESSONS 12-04, 12-08).
- Before saying "ready": run the gate's read-only checks and report exit codes: topic=`storycheck`; script=`storycheck`+`shotcheck`+`dialcheck`; prompts=`refboard check`+`covcheck`; moodboard=`fullboard`; 3d=`blockcheck`+`vfxcheck`+`edit/hf_animatic/index.html`; stale-file guard (files newer than the last approval).
- Spend: quote → `tools/ledger.py add` → the owner approves count/model/credits. Chain with `&&`, never `;` (12-04). Spend only via `hfgen`.

## Models (verify prices with MCP `models_explore` / `hfgen cost` before quoting; never from memory)
- **Speaking/scene takes: MAGI-2 1080p + 3D camera reference** `edit/vref_<G>.mp4` (`tools/vref.py SLUG --all`; `takegen.py` default `magi_2`, refuses without vref). ≈2.5 cr/s flat, no draft. Seedance only on his word (12-07 STANDARD TAKES).
- **Hologram plates / cheap fixes: Wan 3.0** (480p ≈0.75 cr/s), start frame = Soul Cinema still. Wan blanks readable text at 480p; no text in plates (12-05).
- **Images (storyboard, moodboard, assets, keyframes, still fixes): `agy` native Banana 3 (`tools/imggen.py`, `--backend agy`, 0 Higgsfield cr, DEFAULT 2026-12-11).** Under `agy`: moodboard = **1 hero look still** (with picked world + cast refs; no 6× `soul_cinematic`); `@char`/`@tag` auto-resolves project `coverage.md` override first → `ideas/cast/` fallback (one-off project outfits stay in `projects/<slug>/assets/people/`, never overwrite `ideas/cast/`); quota floor 15% of Gemini 5-hour pool (`agy usage`). Switch back to Higgsfield combo anytime with `--backend hf` (`gpt_image_2_6` storyboards + 6× `soul_cinematic` moodboard no-refs + `seedream_5_5` 2k assets).
- Storyboard panels = intent; **3D animatic = camera authority** (12-08).
- 3D build/rebuild and story/dialogue/VFX writing run on **Opus 5.5** fresh agent (`[3d]` / `[story]` in description); the rest on Sonnet/Haiku.

## Voice
- **Voice = the video's own native audio** in the take (`TAKE who:`; lips on camera). No ElevenLabs/TTS laid over, no dub (12-05). `VO`/`CARD`/`SFX` only on purpose. Spell the brand phonetically (brand.json say_as) INSIDE the quoted line (12-05).

## Script rules (tools enforce; never relax a limit, fix the brief)
- shotcheck: avg shot ≤2.5 s, none >4 s, inserts ≥25 % (waived by `.allow-no-inserts`), ≤2.7 w/s, one speaker per shot, line needs words×0.4+0.6 s, group ≤15 s.
- dialcheck: dialogue-first; `LENGTH:` = real cut length; flowing floor 2.1 w/s; two clashing BELIEF lines; value test + listen test.
- Cast: Theo and Mira work TOGETHER against the outsider (12-04). Fiction labelled "Illustrative example" may invent numbers (12-08); real brands/results must be real and sourced.
- Use ≈ not ~ in briefs.

## File formats that cost us rounds
- `prompts/storyboard.md`: boardgen and fullboard read different layouts → keep CONTINUITY, `SHEET n of N`, REFS **and** the `## Panel map` rows `| n | what | sheet |` (12-09). After reformatting any file, diff against the backup.
- covcheck wants camera ids, a PEOPLE section, REFERENCE MAP lines, a prop sheet for every I<n> (12-06). storycheck wants 17 sections.
- Coded hologram panes are inserts (I); fold into generated shots as text-free picture when the film is "AI end to end" (12-08).

## Working rules (the owner's corrections)
- Don't run a tool with a guessed flag; read its header first (a past `--help` on an action-tool ran a real action).
- Say "verified" only with evidence from the thing itself; label the rest unverified.
- A comment/approval click lands in the inbox (`tools/inbox.py`); "act on the inbox" is the cue for the next step.
- Preview link first, end turn, THEN the pick card (never both).
- Before any frame, still, sting, end card, voiceover, bed: use the brand files in `local/brand/` (logo, fonts, tokens); never redraw. The end card is `scene.endflight` (4.0 s), logo `logo.lockup-white`, colours `--sc-*` tokens, fonts `font.*`. `tools/holo/brand.py` resolves them at build time (edit/hf_main/brand.json) and `holo.py check` fails if the end card is not the kit's.
