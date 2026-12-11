# LESSONS-CORE: the rules still in force (curated 2026-12-11 from LESSONS.md -)
Read this instead of LESSONS.md (134 KB). Each rule cites its source line: `python3 -I tools/lessons.py show <n>` for the evidence.
Newer lessons than the last cite: `python3 -I tools/lessons.py core --new`. Where a later lesson reversed an earlier one, the later wins (section 10).
Checked by `tools/harnesscheck.py` (every L<n> must exist). Code is the truth over prose: a gate's own limits win over any line here.
STANDARDS.md = the short defaults pasted into worker briefs (dated cites); this file = the same rules by task with line cites + the reversals table. If they disagree, the newest LESSONS line wins: fix both.

## Contents
1 story + dialogue · 2 script / brief · 3 prompts · 4 assets + 3D · 5 camera · 6 takes · 7 voice + sound · 8 edit + VFX · 9 spend + gates · 10 reversed rules · 11 review + process

## 1. Story and dialogue (stage: topic)
- Story gate before any shot list: visible target, stakes, a turn; craft can pass and still not sell, so show what the brand DOES with the data.
- Pair a TRUE brand story with a film plot of the same structure; random deck combos with the product bolted on fail his taste.
- Cast: 1-2 invented characters; Theo and Mira are one crew vs an outside rival; Mira lands the winning hit; a winner cue before the reveal.
- A character who matters is SEEN doing her job at first sight and says a line; a speaking character needs a character sheet.
- One geography, opponents share the frame, one layer of meaning at a time; run a silent storyboard retell test.
- Dialogue-first is the default: want sentence, listen-only scene, every line a move; two clashing BELIEF lines (dialcheck).
- Explainer/docent shorts: `STYLE: flowing` in ## DIALOGUE; density is a FLOOR as well as a cap (floor value in section 10).
- Story planning, VFX plan and the dialogue run on Opus 5.5 (fresh agent, `[story]`); story.md needs CAMERA ARC, EMOTION ARC, `## VFX PLAN` (max 4 effects).

## 2. Script / brief (stage: script; gate `tools/shotcheck.py`, `tools/dialcheck.py`)
- Cut density is enforced by shotcheck, never relaxed: avg shot <= 2.5 s, none > 4 s, words <= 2.7/s, inserts >= 25 %, AI group <= 15 s (limits in tools/shotcheck.py LIMITS).
- A spoken shot lasts >= words x 0.4 + 0.6 s; same speaker continuing = + 0.3 s.
- Every generated shot names camera (angle+size+lens), move, emotion; `## Characters` with wardrobe.
- Voice tags: `TAKE who:` default, `TAKE who@n:` carried over an insert, `VO who:` only by choice, `CARD:` text.
- Never two coded inserts adjacent: question on a face -> real screen -> reaction.
- Numbers: exact is exact (units, views, category for creators); estimates labelled; fiction shorts may invent, labelled.
- (ad-intel example) A rival store is anonymised (no name, domain, logo); never show product-page model faces; no minors.
- A long end hold goes in edit/cutaways.json `_end_hold`, never by lengthening the brief row.

## 3. Prompts (stage: prompts; gate `tools/preflight.py`, skill rv-slop-gate)
- Bound prompt 110-156 words/s; takegen refuses > 170; one-line refs, one-clause hand actions.
- Every cast person in a take shot gets a body action in its own clause (walks / stands / sits...), a walker gets a gait.
- Seedance draws whatever a bound sheet shows: bind only what the shot needs, single-panel crops; a person seen through glass still needs a sheet.
- Each still or panel names ONLY who is in it; exact headcount ("only these two people").
- First shot of every take names the location tag; a rerun re-checks its refs (stale refs inherited).
- Brand words are respelled INSIDE the quoted line (`tools/say.py`): the say_as spelling + "dot <tld>".
- Camera line: shot size first, then angle, ONE move, lens/height as a hint; locked = "fixed camera position, no camera movement, no drift".
- Never camera-hardware words ("locked tripod"): the model draws the rig.
- Lights get a height in metres; real references before staging (refboard).
- boardgen.py and fullboard.py read different layouts of prompts/storyboard.md: write BOTH in the prompts stage ('## CONTINUITY' + a fenced block, then '## SHEET k of N — panels a, b' with 'REFS:' and a fenced prompt; AND a '## Panel map' with one row per panel '| n | ... | sheet |'); moodboard lines… (2026-12-09)
- MOVEMENT IN TAKE PROMPTS: the 3D camera reference moves a one-pose mannequin that glides, and the video model copies the glide and the staging when a prompt only says where a person is. Every cast person in a take shot needs a stated body action in their own clause (walks / stands still / sits / lea… (2026-12-10)

## 4. Assets and 3D (stages: moodboard, 3d, assets)
- Default image backend = `hf` Higgsfield again (owner, 2026-12-11, until further changes); `agy` (self-reported Banana 3, unverified; `tools/imggen.py --backend agy`, 0 cr) is opt-in: across storyboard, moodboard (**1 hero look still** with picked refs, no 6x `soul_cinematic`), assets, keyframes, and frame edits; `@tags` resolve project `coverage.md` override -> `ideas/cast/` fallback so one-off outfits stay project-local; quota guard 15% 5h floor.
- Fallback `--backend hf` switches back to the Higgsfield combo: B&W storyboard (`gpt_image_2_6`) + 6x `soul_cinematic` stills (never give `soul_cinematic` an image ref) + assets (`seedream_5_5` 2k); ONE labelled sheet per space, not one gen per camera.
- Storyboard panel numbers wrong? `tools/relabel_sheet.py`, never re-roll.
- Storyboard = intent, the 3D animatic = camera authority; approve the board as-is.
- 3D blockout = `python3 -I kit3d/build.py <stage.py>` (scene -> blockcheck -> frame coverage -> animatic -> frames, ~20 s).
- Frame coverage by AREA: wanted body > 40 % of the 9:16 frame = ERROR; check animatic frames by eye too.
- 3D builds run on Opus 5.5 (fresh agent, `[3d]`), never a fork.
- The 3D step is a gated stage: blockcheck exit 0 + edit/hf_animatic.
- Image models ignore compass words: write plate prompts in SCREEN words.
- One-off character sheets use the 3-panel house format (left: one tight face close-up | middle: headless neck-down front outfit | right: head + outfit from behind, hands empty) so video models never average several tiny faces into drift; a 4-panel turnaround was caught as a mismatch in review (2026-12-11)
- Room/location asset sheets repaint the Blender 3D layout sheet (kit3d/build.py --blender -> assets/blockout/layout_sheet*.png), never freehand text-to-image; enforced in covcheck.py --plan, review.py NEXT['3d'] and rv-asset-bible (2026-12-11)

## 5. Camera (skill `camera-direction`, `tools/shotplan.py`)
- Plan from the tool, not the docs: `shotplan.py --type <scene> --duration <s> --brief`; `--fit` on FLAG.
- Every generated shot has one motivated move; <= 25 % locked (shotcheck); the owner prefers at most 1 locked unless asked.
- Exactly ONE handheld shot, at the break; never two push-ins in a row; no speed adverbs.
- Power shifts with size in frame and who moves, not a low angle on a close-up; close-ups within ~0.5 m of eye level, 35 mm+.
- 9:16 lens sums use the 36 mm frame HEIGHT (28 mm = 65 deg tall, 40 deg wide).
- Two people talking face each other on one side of the axis; measure every camera plan in the 3D set.
- A oner = chained shots whose end pose is the next start pose.
- Wire camera-direction + tools/shotplan.py into review.py NEXT['topic'], rv-brief, rv-storyboard, shotcheck.py (a 'SHOTPLAN: <type>' line is required from 2026-12-12 with 8+ generated shots; drift and recipe long lenses allowed; handheld at most one) and blockcheck.py (parses 'drift X m'): an upstrea… (2026-12-11)

## 6. Takes (stage: takes)
- Standard take = MAGI-2 1080p + a 3D camera reference per group (`tools/vref.py SLUG --all`); takegen refuses without the vref.
- Run ONE take group first and let the owner look before the rest.
- hfgen timeout != failure: `higgsfield generate wait <job_id>`, never resubmit (double spend).
- Fetch results by tag with `tools/hfresult.py`, never "the biggest file".
- Wrong people/prop in one scene = a Wan patch (~3 cr), not a retake; a wrong gesture or whole wrong shot = retake.
- A Wan fix must fit in: no showy move, colour- and loudness-matched to its neighbours.
- Transcribe every take with `--prompt` before review (`tools/transcribe.py`).

## 7. Voice and sound
- Voices are the takes' own native audio; never TTS/dub unless the owner chooses VO.
- Captions = script lines aligned to heard times, never raw whisper text.
- Pauses measured with silencedetect, not whisper gaps.
- Each take clip is its own audio asset at dialogue loudness; alimiter needs `level=0` for a ceiling.
- Music bed = one steady, continuous bed, pre-ducked under speech (`holo.py main`), no mid-phrase joins.
- L-cut the voice tail (<= 1 s) under the next clip.

## 8. Edit and VFX (stage: edit)
- Takes review = `autocut.py SLUG --full` (whole takes); cut only when the owner asks.
- Never pad with a frozen frame; never trim inside a shot; end a range 2+ frames before a measured cut.
- Never cut to an insert mid-word: cutaways sit on top of the running take in a pause; snap insert edges within 0.35 s onto the cut.
- `tools/cutqa.py SLUG` must pass before any "done"; audit the whole cut with a fresh agent (40 frames + transcript).
- Media srcs carry `?v=<mtime>` (cached old take otherwise).
- Inserts are live Hyperframes code, never baked video; data beats are kinetic, from real kit parts.
- AI films: hovering tracked panes, not insert cutscenes; a pane shot >= 1.5 s.
- Hologram VFX = its own project exported into the main one (`tools/holo.py`); a recurring pane opens at once in its previous state.
- Track panes from static background anchors only; panes ~0.5-0.65 opacity, radial glow, soft edge.
- Brand kit first: query `studio brand` before any frame, sting, end card, voice or bed; never redraw.
- Delivery renders from full-res original takes (`holo.py main SLUG --final`).
- hf_subcomp.py also splits the storyboard-placeholder panels and the end-card placeholder (class board/real) into compositions/placeholders.html and gives the id-less end card an id: Studio lint on a half-generated cut is then 0 errors, 0 warnings (2026-12-11)
- review.py appends ?v=<mtime> to media URLs and sends Cache-Control: no-cache, so a regenerated image never shows the stale cached file (thumb or zoom) (2026-12-11)

## 9. Spend and gates
- 0 credits by default; any spend: quote -> `ledger.py add` -> The owner approves count, model, credits (root CLAUDE.md).
- Run `ledger.py add` ON ITS OWN, read its output, then generate; never `;` or a pipe before the spend; close by the printed id.
- takegen refuses without an open ledger line for the rung (item 6).
- Never rewrite ledger.csv by hand.
- Spend gate by rung (code truth, tools/gate.py NEEDS): M needs prompts, R1 needs 3d, R2-R4 need assets; R3+ also needs gate-<scene>.md GO.
- Before quoting an image model: MCP `models_explore` + the previous ledger.
- Approval is the owner's click; gate.py refuses a stage whose files are older than its inputs.
- Book only through the studio MCP `book` tool.

## 10. Reversed rules (the later line wins)
| Old | Now | Winner |
|---|---|---|
| Takes = Seedance 2.5 draft 480p only | MAGI-2 1080p + 3D vref (says "supersedes") |
| Seedance 2.0 R2 rung (rv-credit-ladder table) | retired |
| VO = one ElevenLabs take per voice | native take audio, VO only by choice |
| Default photo/asset model gpt_image_2_6 (root CLAUDE.md) | default is `hf` again (2026-12-11); `--backend agy` opt-in (0 cr, 1-still moodboard); `--backend hf` for Higgsfield combo (seedream_5_5 / gpt / soul_cinematic) |
| tools/blockout.py builds the blockout | kit3d/build.py (MAP.md says the same) |
| Spoken shot >= words x 0.4 + 0.3 s | + 0.6 s; same speaker + 0.3 | /|
| Flowing dialogue floor 2.3 w/s | 2.1 w/s |
| autocut freezes the last frame of short shots | never pad with a frozen frame |
| Short shots re-made with Wan stretch | recipe thrown away |
| Per-shot start/end keyframes | behaviour sheets |
| The edit adds no zoom | free punch-ins via edit/moves.json to fix a take | (fixes only) |
| Coded insert cuts as proof | hovering panes for AI films | for AI films |
| Mira v1 sheet (Element 6feb6291) | v2, Element 88abc646; never use v1 |
| R1 needs moodboard (root CLAUDE.md, gate.py docstring) | R1 needs 3d (gate.py NEEDS) | code |

## 11. Review and process
- The owner reads rendered UI (review page / Studio), never raw markdown; look first, ask second.
- Review and Studio clicks land in the inbox (tools/inbox.py); "act on the inbox" is the cue for the next step.
- A picked topic becomes projects/<date>-<slug>/ at once; end with the Studio link.
- Visual sweeps go to a subagent with ONE contact sheet; second look before an agent's visual claim costs footage.
- A lesson: ONE line `- YYYY-MM-DD [both|daily] lesson - evidence`.

(Curated through L271 of LESSONS.md; later lessons: `python3 -I tools/lessons.py core --new`.)
