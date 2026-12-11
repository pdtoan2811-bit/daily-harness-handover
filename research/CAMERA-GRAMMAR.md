# Camera grammar: a director's dictionary for AI video prompts (2026-12-11)

Built from web research (StudioBinder, Wolfcrow, PremiumBeat, NoFilmSchool, CineD, Adorama, Videomaker, BFI, Wikipedia on Kurosawa, Murch via NFS). Tags: **[src]** read on a page, **[inf]** our synthesis, no source gives it. Seconds per scene type are mostly **[inf]**; test them. Source list at the bottom.

## 0. Use it for ANY idea (the general method)
The samurai pieces below are WORKED EXAMPLES. The reusable parts are this method, the intent table, the scene-type library (section 8, 18 types) and the tool.

**Method** (also in `research/camera-grammar/grammar.json`):
1. Say what the audience must KNOW and FEEL in this beat (one line). If a shot only looks cool, cut it.
2. Objective (watching) or subjective (one person's view)? One viewpoint per shot.
3. Pick the scene type recipe below; take its beats; scale pct to your duration.
4. Distance = shot size and lens; height = angle; intimacy = closeness to the eyeline.
5. Protect geography: establish the space with a wide, keep screen sides and the 180 degree line, re-establish after close shots.
6. Hold vs cut: hold while a feeling builds, cut when it changes; cut in the middle of a movement; a held shot needs a new beat every 3-4 s (inferred).
7. One shot = one subject action + one camera move + one lens; never stack two moves.
8. Check the cut with tools/shotcheck.py; any hold over 4 s is a deliberate, noted exception.

**Tool**: `python3 -I tools/shotplan.py --list` | `--type horror --duration 30` (cut plan, checked against the daily rule) | `--type duel --duration 45 --mode oner` (one camera path, clip joins marked) | `--mode hybrid` (holds stay one shot, the rest cuts) | `--json`. Output is a timed table with a prompt phrase per shot. To add a scene type, add one entry to `grammar.json`; evidence field says sourced / mixed / inferred.

**Intent to camera** (pick by what the beat must make the audience feel):
| Intent | Camera choice |
|---|---|
| dominance | low angle, below the eyeline; slow dolly; hide their face in OTS (src) |
| vulnerability | high angle, tight shallow frame, small in the frame (src) |
| intimacy | tight framing near the eyeline, locked-off or very slow push, 85mm+ (src) |
| distance | wide framing, pull-out, long lens (src) |
| unease | off-centre or Dutch tilt used once at the pivot, wide 18-24mm, empty space (src) |
| urgency | handheld, short cuts, moving camera, wide lens close to the action (src) |
| calm | centred, tripod, longer shots, spacious wide frame (src) |
| curiosity | slow push-in, subject hidden then revealed (src) |
| wonder | extreme wide, crane or drone, tilt up, low angle (src) |
| humour | wide static frame, reaction cuts, gag left in the margin (src) |
| claustrophobia | too many close-ups, tight frame, Dutch plus shallow DOF (snippet) |
| freedom | open wide, drone or crane, camera moving with them (inferred) |
| nostalgia | soft focus, long lens, slow drift (inferred, no source) |

Objective (wide, distant) shots suit extreme emotional weight; a detached observer can intensify it. Per-shot seconds and lens mm for most new types are inferred: treat them as a first draft and test.

## How to prompt a shot (the 6-slot rule)
Every shot states: **size + angle + ONE lens + DOF + ONE move + what the subject's body does.** Never stack two camera moves. Keep the lens and the screen side of each person constant across a scene. Hold Dutch back for the pivot beat.

## 1. Shot sizes
| Size | Frames | Job |
|---|---|---|
| EWS | tiny figure in the place | isolation, awe, being overwhelmed |
| WS | full body + setting | how the person fits the place; shows technique in a fight |
| MS | waist up | intimacy with the room still visible; the buffer before a CU |
| MCU | chest up | face favoured, some distance kept |
| CU | face | emotion and reaction at key moments |
| ECU / insert | eyes, hand on tsuba, blade | intense focus on one detail; sells weapon action |

## 2. Angles
| Angle | Meaning |
|---|---|
| Eye level | neutral, real life |
| Low | power, dominance; a blow looks stronger |
| High | small, vulnerable, losing. In a fight: start low on whoever is losing control, move to eye level as they take over |
| Dutch | wrongness, disorientation. Use once, at the pivot, after straight frames. Overuse kills it. Chaos, not a clean duel [inf] |
| POV | exactly what the character sees; sits between a look shot and a reaction shot |
| OTS | orients space and implies connection. Give the speaker about 2/3 of the frame. Moving out of OTS into a single marks a shift or isolation |

## 3. Movements
| Move | Effect |
|---|---|
| Push in | tension or intimacy; hints at inner thought |
| Pull out | reveals context; isolation or detachment |
| Track / truck | follows the subject, fluid and immersive. Sideways track in a fight shows footwork |
| Orbit / arc | menace, rising tension, spatial awareness |
| Pan / whip pan | reveal or follow; whip pan = energy and can link two people without a cut |
| Tilt up | scale, dominance, awe |
| Crane | grandeur, establishing |
| Handheld | raw, immersive, subjective; chaos. Overused in fights, hides weak choreography |
| Steadicam / gimbal | smooth; shows choreography most cleanly |
| Dolly zoom | disorientation, internal conflict (sources disagree on the exact meaning) |
| Rack focus | moves attention inside one shot: speaker to listener, person to object |
| Locked-off | meditative or cold; time feels present; best for stillness and standoffs |

## 4. Lenses (full-frame equivalent) and depth of field
| mm | Look | Use |
|---|---|---|
| 14-24 | deep DOF, face distortion, space exaggerates movement | dread in empty rooms, awe, fights that must feel present, intense close faces |
| 28-35 | spacious, near human vision | master shots, the neutral default |
| 50 | natural, recognizable background | normal dialogue, calm |
| 85-100 | flattering; detached observer OR tender and lonely (both are true) | portraits, thinking, loneliness at wide aperture |
| 135-200 | compression, isolation, subjects bigger, bodies closer | duel two-shots (blades look nearer), suspicion, distance |

DOF: **shallow** isolates one person (thinking, vulnerability, claustrophobia with Dutch); risky in fights where geography matters. **Deep** keeps all sharp (wide scenes, moving camera, fights). **Rack focus** = reaction beat. Soft focus = dream or memory.

## 5. Scene recipes
### Normal dialogue (calm)
Master WS first, then MS/MCU, OTS, singles as it tightens. Eye level, 35-85 mm, shallow on the speaker in OTS. Mostly static, or one slow push-in as it tightens. Singles 2-4 s, reactions 1-2 s. Hold the medium longer before cutting to OTS if the scene is a duel of words. Cutaways to a prop or the room relieve tension.

### Tense / confrontation
Tight framing, MCU to CU, ECU on a detail (eyes, hand). Low on the dominant, high on the vulnerable. Telephoto compression OR 18-24 with faces close. Shallow DOF, rack focus to the listener's reaction. Slow push-in, orbit for menace, handheld for instability. Faster cutting raises intensity; a long held OTS can also hold unbearable tension (hold 8-12 s with a new beat every 3-4 s).

### Thinking / contemplation [mostly inf]
MCU to CU, eye level or slightly high, 85-135 mm, shallow. Locked-off or a very slow push-in. Hold 6-12 s. Rack focus from face to the object being thought about.

### Mood
| Mood | Recipe |
|---|---|
| Calm | wide spacious frames, longer shots, locked off |
| Dread | empty ordinary space, 18-24 mm, slow pull-out or push-in, Dutch sparingly |
| Melancholy / loneliness | EWS or WS with negative space, 100 mm+ at wide aperture |
| Awe | tilt up, ultra wide 14-24, low angle, landscape |
| Power | low angle, OTS hiding the subject's face, slow dolly |
| Vulnerability | high angle, tight and shallow |
| Decompress (after a climax) | cut to a wide with negative space |

### Fight / duel (samurai) - worked example
- **Establish** a wide or high shot: the ground, the wind, both fighters. Re-establish with a wide after a run of close shots.
- **Standoff**: telephoto two-shot (flattened), face CU, hand-on-hilt insert, feet in wet ground, environmental cutaway. Real time, silence, wind only. Kurosawa's Sanjuro: about 20-26 s of motionless standoff, then the strike lasts about a second (BFI, Deep Focus).
- **Wind-up**: one micro-movement (thumb on the tsuba, a breath). Do not open at peak intensity.
- **Strike**: 1-2 shots under 1 s, cut mid-motion (Kurosawa cuts on action, shows one move in separate shots). Hook-style hits in profile, thrusts straight on or over the shoulder.
- **Aftermath**: held profile of the winner, the loser falls, slow motion only here (2-4 s), then a wide to show positions. Music only when the winner walks away.
- **Geography**: different clothing colours (not both dark on a bright ground); stage so each move reads from the camera; do not sit on one fighter's back for the whole exchange.
- **Kurosawa kit**: long lenses and several cameras at once, axial cuts (jump toward or away from the subject), weather as a character (rain, dust, wind). Slow motion everywhere (Hero) abstracts the fight and kills tension.
- Modern brawl reference: 42 s, 31 cuts, about 1.35 s per shot. A samurai duel should feel nothing like it: long holds, then very few very short shots.

## 6. Long scene: where to hold, where to cut
**Rules** (Murch: emotion 51%, story 23%, rhythm 10%, eye-trace 7%; never give up emotion for story):
1. Cut when the audience's feeling changes; hold while it builds.
2. Hold when time passing, dread or consequence IS the point (Touch of Evil bomb).
3. Hold on a reaction and withhold the cause: that is suspense.
4. Hold a two-shot for connection; cut to singles once emotion escalates.
5. Cut for punctuation, energy, comedy, scares, reveals.
6. A held shot dies if nothing changes in it: put a new beat in the frame every 3-4 s [inf].
7. Cut in the middle of a movement, not after it.
8. Comfort ranking: wide master, then OTS/mediums, then CUs. Start close and pull back to reveal the room, or start wide and push in.

**Reference shot lengths**: action films average 4.0 s per shot, drama 14.8 s (Cinemetrics via Stephen Follows). Our `shotcheck.py` limits (avg 2.5 s, none over 4 s) are stricter than any film; a hold over 4 s is a deliberate exception noted in the brief.

| Scene type | Shot length [inf] |
|---|---|
| Dialogue singles | 2-4 s; reactions 1-2 s |
| Tension build | 4-8 s, one hold 6-10 s |
| Standoff | one hold 8-20 s, or 3-6 s each |
| Action burst | 0.3-1.5 s |
| Reveal | 2-3 s approach, 3-5 s hold on the thing |
| Aftermath | 5-10 s held, no new information |

**60 s scene template** [inf]: Establish 0-6 s (one wide or slow push) -> Approach 6-16 s (3-4 shots of 2-4 s, moving toward the threat) -> Tension hold 16-28 s (ONE 8-12 s shot, beat every 3-4 s) -> Burst 28-36 s (6-9 shots of 0.7-1.5 s, cut on action, object inserts) -> Aftermath 36-60 s (one long held shot, slow drift). For 30 s: 2 approach shots, aftermath 6-8 s. For 90 s: a second tension cycle before the burst.

**Making one long take dynamic**: blocking that re-composes the frame (a track to profile, a person enters behind to make a two-shot, rack focus to the newcomer); a move toward the action; travel through space to reveal; pull back to reveal the room; characters entering or leaving; rack focus. Avoid purposeless movement.

**Hybrids**: oner as the exception in a quick-cut piece (The Bear); an establishing long take then coverage; a long take only at the key moment.

**AI-video constraint**: models give about 5-16 s per clip, so a "long take" is chained clips. Last-frame chaining gives a pixel match but the model decelerates at the clip end, so the next clip starts from rest (a hitch). Generate 1-2 s extra, seed from a frame before the slow-down zone (last 10-15%), trim the tail, hide the join on a whip pan, a dark passing object or a dark frame with motion already at speed on both sides [join trick: inf, from Rope]. One clip = one beat. Burst section needs no chaining.

## Conflicts and gaps (honest list)
- 85-100 mm: "detached" (PremiumBeat) vs "intimate" (Adorama). Both true; prompt the one you want in words too.
- Dolly zoom meaning differs by source.
- Sanjuro standoff: 20 s (BFI) vs 26 s (Deep Focus). The "one-cut duel" claim is unsupported.
- No source gives mm for Kurosawa, shots per scene type, or thinking-scene specs. Those are [inf].
- Several fight facts come from search snippets, not read pages.

## Sources
StudioBinder (camera shots, movements, OTS, Dutch, fight scene storyboard, dynamic fights, complex master, editor rhythm) · Wolfcrow (fight shots, focal length) · PremiumBeat (fight cinematography, 3 rules action, lenses and emotion) · Adorama language of lenses · NoFilmSchool (long take, six long takes, The Bear, Murch rule of six, plan scene coverage, popular focal lengths) · CineD suspenseful long take · Videomaker camera angles · Stephen Follows average shot length · BFI Sanjuro last duel · Deep Focus Sanjuro · Wikipedia Kurosawa technique, Long take · HackerNoon chaining AI clips.

## Example frames (find them, reuse them)
52 frames from our own kit3d engine: `research/camera-grammar/img/`, machine index `research/camera-grammar/index.json` (fields: group size|angle|move|lens|recipe, name, lens_mm, angle, move, what_to_notice, stage_call = the exact `st.cam(...)` line). Scene file `kit3d/examples/camgrammar/stage.py`; regenerate with `python3 -I kit3d/examples/camgrammar/gallery.py`. To stage a new shot like one of these: grep the name in index.json, copy its `stage_call`. Visual page: `research/camera-grammar.html`.
Not producible by the engine (use words in the take prompt, check on real takes): depth of field and rack focus, dolly zoom, Dutch roll, whip-pan blur; handheld is only jitter; faces are faceless blockout heads.

## 7. Long one-shot (oner): how to design the camera path (any idea; the 45 s duel is the worked example)
Sources: NoFilmSchool (6 kinds of long take, long take, 1917, Touch of Evil), StudioBinder long take, ShotZero (The Studio), Videomaker how to shoot a long take, CineD, Wolfcrow, plus HackerNoon / Opus / Runware / invideo for AI chaining (vendor blogs, anecdote, no controlled tests). Not found: any page analysing a one-shot samurai duel; no rule for how to END a take or a "beat every N seconds" (both [inf]).

**Types and what each is for**: establishing (drop the viewer into the place), tracking/travel, action (be beside the people: Children of Men, Oldboy hallway), stationary (a held wide: Tarkovsky), reveal, fake/hidden-cut (Rope; 1917 is about 30 stitched shots). Only use one if the story needs the duration. A samurai duel oner is a hybrid: tracking approach, stationary standoff, action burst.

**Path grammar**
1. Decide the emotional destination first, then link 4-6 strong compositions into one route. Each held moment must be a good frame on its own; framing, level and depth should change along the way (wide -> medium -> orbit -> close -> pull-out).
2. Motivated moves (a look triggers a pan, a walker is followed) read as natural; unmotivated moves make the camera a presence that leads the eye. Use big moves sparingly.
3. Re-compose by blocking, not by cutting: someone enters behind, crosses the foreground, two people swap sides of frame, rack focus to the newcomer (hold a beat after the rack so it lands).
4. Tension needs new information. Put a visible event (a reveal, a turn, a door) every 4-8 s [inf]; a corridor works because each turn and door is a beat and the camera withholds what is behind. Dramatic irony (audience knows, characters do not) sustains a long hold.
5. Camera distance is feeling: constant distance behind = observing or trapped; push in = commitment; pull out at the end = consequence, hold on the result.
6. Move toward the action in the tension phase; wide to close in one take is legal (Touch of Evil: aerial to a close track).
7. Ending: hold the payoff (Touch of Evil: the explosion; Goodfellas: they reach the table). [inf] At the turn be close and still on face or blade; end on a held wide or a push on the result.

**Planning method**: beat sheet with timestamps -> choose the rig (it sets the route) -> floor plan with both people's tracks and the camera path as numbered waypoints -> previs (our kit3d blockout is exactly this) -> marks and cues tied to action -> safety coverage (separate standalone shots of each big beat; cut-aways). 1917: storyboarded 5-6 times, camera paths mapped through the sets, about 4 months of prep.

**Duel-specific**: keep the camera on ONE side of the axis; the axis moves with the fighters; cross it only on a motivated move (push in, whip pan, a body passing the lens). Wider lens and a longer-held master so geography never gets lost. Oldboy hallway = one lateral track on one side of the corridor. Hand the camera between fighters with a push past one shoulder, a rack focus or a whip pan [inf]. Impact lands when the actor moves INTO the camera after the hit. Nearest samurai example: Crazy Samurai Musashi (77-minute single take; critics call it repetitive: do not overlong).

**Hiding cuts** (for fake oners and for AI chaining): dark surface or blackout; a passing object or line of verticals (fence posts); a person or banner crossing the lens; a doorway; whip pan; extreme close-up plus pan; cut on movement after a person leaves frame; fade-to-colour. Avoid costume swaps in the same framing.

**AI one-shot (chained clips)**
- Models give about 5-16 s per clip, so 45 s = 3 clips, each over-generated by about 2 s; put the joins inside a passing object or dark crossing.
- The deceleration hitch: generators ease to stillness at clip end, so the next clip restarts from rest. Fix: over-generate, find where motion stops accelerating (last 10-15%), seed the next clip from a frame BEFORE it, trim the dead tail, speed-ramp if a catch remains, judge at full speed.
- Frame-only chaining drifts (camera speed, light direction, geography). Better: pass the previous clip's trimmed end plus the locked character and location references every pass; re-inject references each time; export the seed frame at full resolution; make a new character sheet when costume or damage changes; log each frame's generation depth. Sources disagree on chain length (stop after about 2 extensions vs 2-4): treat as anecdote and test.
- Cut instead of extending for lip-sync, exact-match shots and big camera moves.
- Prompt per segment in time order: duration, start frame, path, end frame, "one continuous flowing movement, no cuts". One subject action + one camera move per beat. Name the physical transition (doorway, banner) and ease into it ("decelerates as it nears the post, then accelerates"). Lens in every prompt. Put the continuity clause once per prompt.
- Do NOT generate a whole fight in one pass. Keep the standoff in the long clip; the clash in its own short clip or cut.
- Unverified vendor claims: Kling about 15 s, Veo 3.1 extensions to about 148 s; check current docs.

**Worked example, 45 s samurai duel oner** ([inf], from the sources above; frames below in the gallery, same numbers):
| Time | Camera / size | Angle | Lens | Move | In frame | Join |
|---|---|---|---|---|---|---|
| 0-6 | wide, behind a fence | eye | 35 | slow creep forward | lone samurai walks a rainy temple path to a gate | start |
| 6-12 | wide to medium | slightly low | 35 | lateral track alongside | a lantern-bearer crosses the lens; samurai stops at the gate; rival revealed | |
| 12-15 | medium | eye | 50 | gentle push through the gate | both men visible; rack to the rival | JOIN A: gate post / dark crossing in the last 2 s |
| 15-22 | medium two-shot | eye | 50 | slow 90 degree orbit, same side of axis | standoff, hands on hilts, rain, rack swaps sharp man | seed before deceleration, re-inject refs |
| 22-27 | close on the rival | slightly low | 85 | push in, then hold (the turn) | eyes; first move; a banner passes the lens | |
| 27-30 | medium | eye | 50 | follow the sword | first clash begins | JOIN B: body or banner crossing the lens |
| 30-36 | medium-wide | eye | 35 | fast lateral track on the axis | clash across the yard; one man falls back | |
| 36-41 | medium to close on the hero | low | 50 | push past the fallen man's shoulder (handoff) | hero's reaction; the decisive cut | |
| 41-45 | wide | high | 35 | slow pull out, then hold | one standing, one fallen, rain | end, held |
Each segment holds one new visible event, each join sits inside a passing object, and a standalone standoff and clash exist as backup coverage: if a join drifts, replace the weak segment with a plain cut instead of re-rolling.

## 8. Scene-type library (18 types; beats as % of the duration)
Generated from `grammar.json` (`tools/shotplan.py --md-recipes`). Beat percentages and most per-shot seconds are inferred starting points; a sourced principle sits behind each (see sources).

### Normal dialogue (calm) (`dialogue`, evidence: mixed)
| Beat | % | Size | Angle | Lens | Move | DOF | Cut |
|---|---|---|---|---|---|---|---|
| Establish | 15 | WS | eye | 35 | locked | deep | hold |
| Exchange | 60 | OTS | eye | 50 | locked | shallow | mid |
| Turn | 25 | MCU | eye | 85 | push | shallow | mid |

Shot length 2-4 s. Long take: Yes: a held two-shot or one slow push; a duel of words can hold a medium for a long time. Example: Pulp Fiction diner, Godfather office (OTS holds). Mistakes: crossing the 180 line, switching lens between matching shots, 50/50 OTS (give the speaker about 2/3).

### Tense confrontation (`confrontation`, evidence: mixed)
| Beat | % | Size | Angle | Lens | Move | DOF | Cut |
|---|---|---|---|---|---|---|---|
| Face-off | 25 | WS | eye | 35 | locked | deep | hold |
| Pressure | 45 | MCU | low on dominant, high on weak | 85 | orbit | shallow | mid |
| Pivot | 20 | ECU | slight low | 85 | push | shallow | mid |
| Aftermath | 10 | MS | eye | 50 | locked | shallow | hold |

Shot length 2-8 s. Long take: Yes: a long held OTS with a slow dolly can hold unbearable tension (Godfather). Example: Do the Right Thing diner (tilt), Godfather baptism of tension. Mistakes: Dutch used from the start (save it for the pivot), constant ECUs.

### Thinking / contemplation (`thinking`, evidence: inferred)
| Beat | % | Size | Angle | Lens | Move | DOF | Cut |
|---|---|---|---|---|---|---|---|
| Alone in space | 25 | WS | eye | 35 | locked | deep | hold |
| The thought | 50 | MCU | slight high | 100 | push | shallow | hold |
| The object | 25 | INSERT | eye | 85 | rack | shallow | hold |

Shot length 4-8 s. Long take: Yes: locked-off or a very slow push; rack to the object being thought about. Example: inferred, no named source. Mistakes: busy camera, explaining it with dialogue.

### Fight / duel (sword, standoff then strike) (`duel`, evidence: mixed)
| Beat | % | Size | Angle | Lens | Move | DOF | Cut |
|---|---|---|---|---|---|---|---|
| Establish ground | 10 | EWS | high | 24 | crane | deep | hold |
| Standoff | 40 | WS | eye | 200 | locked | deep | hold |
| Wind-up | 10 | INSERT | eye | 85 | locked | shallow | hold |
| Strike | 10 | MS | profile | 50 | track | deep | short |
| Aftermath | 30 | WS | eye | 35 | drift | deep | hold |

Shot length 0.3-20 s. Long take: Standoff: yes (stillness 8-20 s, Sanjuro about 20-26 s). Strike: no, keep it under 1 s. Aftermath: yes. Example: Sanjuro finale, Zatoichi, 13 Assassins. Mistakes: opening at peak intensity, constant slow motion (Hero), both fighters in the same dark colour, sitting on one back.

### Chase / pursuit (`chase`, evidence: mixed)
| Beat | % | Size | Angle | Lens | Move | DOF | Cut |
|---|---|---|---|---|---|---|---|
| Trigger | 10 | MS | eye | 35 | handheld | deep | mid |
| Escalate through obstacles | 60 | WS | low | 28 | follow | deep | short |
| Near miss | 15 | INSERT | POV | 85 | handheld | deep | short |
| Escape or capture, exhale | 15 | WS | high | 24 | crane | deep | hold |

Shot length 0.8-2 s. Long take: Yes via a continuous follow or drone when the geography is simple. Example: Mad Max: Fury Road, The French Connection. Mistakes: one angle only, no establishing wides so the viewer gets lost, shaky handheld for fun.

### Reveal / twist (`reveal`, evidence: mixed)
| Beat | % | Size | Angle | Lens | Move | DOF | Cut |
|---|---|---|---|---|---|---|---|
| Misdirect / normalise | 50 | MCU | eye | 50 | locked | shallow | mid |
| The reveal move | 15 | MS | eye | 35 | pull | rack | hold |
| Reaction hold | 25 | CU | eye | 85 | locked | shallow | hold |
| Consequence | 10 | WS | high | 28 | locked | deep | mid |

Shot length 1-4 s. Long take: Yes: a camera move that reveals without a cut is the strongest form. Example: Rosemary's Baby pull-out, Scream. Mistakes: giving the subject away in the setup frame, cutting off the reaction too early.

### Arrival / establishing a place (`arrival`, evidence: mixed)
| Beat | % | Size | Angle | Lens | Move | DOF | Cut |
|---|---|---|---|---|---|---|---|
| Wide of the place | 40 | EWS | aerial | 24 | crane | deep | hold |
| Detail or entry | 40 | MS | eye | 35 | follow | deep | mid |
| First character action | 20 | MCU | eye | 50 | push | shallow | mid |

Shot length 1.5-3 s. Long take: Yes: a descent or push from wide into the character is one move. Example: The Shining helicopter opening, Paris Texas. Mistakes: an obligatory forgettable shot, re-establishing a known place.

### Emotional beat (grief, love, reunion) (`emotional`, evidence: mixed)
| Beat | % | Size | Angle | Lens | Move | DOF | Cut |
|---|---|---|---|---|---|---|---|
| Approach | 25 | MS | eye | 50 | push | shallow | hold |
| Contact or look | 40 | CU | eye | 85 | locked | shallow | hold |
| Held reaction | 35 | MCU | eye | 100 | push | shallow | hold |

Shot length 3-6 s. Long take: Yes: a held two-shot or slow push needs no cut; pause about 2 s before a push. Example: Kramer vs Kramer (tight = intimacy, pull-back = separation). Mistakes: too many close-ups (claustrophobic), an unmotivated push, centring everything.

### Comedy (`comedy`, evidence: mixed)
| Beat | % | Size | Angle | Lens | Move | DOF | Cut |
|---|---|---|---|---|---|---|---|
| Setup | 50 | WS | eye | 28 | locked | deep | hold |
| The gag | 15 | MS | eye | 35 | locked | deep | mid |
| Reaction | 25 | CU | eye | 85 | locked | shallow | short |
| Button | 10 | WS | eye | 28 | locked | deep | mid |

Shot length 0.5-4 s. Long take: Yes: a static wide long take is the classic physical-comedy form. Example: Shaun of the Dead / Hot Fuzz (Edgar Wright), Keaton, Chaplin. Mistakes: over-coverage that kills the rhythm, a close-up on a joke that needed the wide.

### Horror / suspense / jump scare (`horror`, evidence: mixed)
| Beat | % | Size | Angle | Lens | Move | DOF | Cut |
|---|---|---|---|---|---|---|---|
| Calm downtime | 20 | WS | eye | 35 | locked | deep | hold |
| Slow build (POV push) | 55 | MS | slight high | 24 | push | deep | hold |
| Scare | 5 | CU | low | 24 | handheld | shallow | short |
| Aftermath | 20 | WS | eye | 35 | locked | deep | hold |

Shot length 0.3-8 s. Long take: Yes, strongly: a slow tracking shot with the threat nearby (Halloween). Example: Insidious table scene, Bly Manor garden, It Follows. Mistakes: scare before build-up, showing the monster fully, no downtime (so no contrast).

### Product / object showcase, ad hero shot (`product`, evidence: inferred)
| Beat | % | Size | Angle | Lens | Move | DOF | Cut |
|---|---|---|---|---|---|---|---|
| Tease / context | 20 | MS | eye | 50 | locked | shallow | mid |
| Hero reveal | 35 | MS | slight low | 85 | orbit | shallow | hold |
| Detail inserts | 30 | INSERT | eye | 100 | push | shallow | mid |
| Packshot hold | 15 | MS | eye | 85 | locked | shallow | hold |

Shot length 1.5-3 s. Long take: Partly: one continuous push or orbit around the object. Example: Apple-style product films (no analysed page found). Mistakes: complicated moves, very shallow focus that reads as under-lit, skipping lighting.

### Montage / travel / time passing (`montage`, evidence: mixed)
| Beat | % | Size | Angle | Lens | Move | DOF | Cut |
|---|---|---|---|---|---|---|---|
| Anchor shot | 10 | WS | eye | 28 | locked | deep | hold |
| Build in rhythm | 70 | MS | eye | 35 | track | deep | short |
| Payoff | 20 | WS | high | 24 | crane | deep | mid |

Shot length 0.7-1.5 s. Long take: Rarely; or one continuous move with time-lapse or day-night change. Example: Hitchcock 52 cuts in 45 s as a pace anchor. Mistakes: even cutting with no rhythm, mixed screen directions that confuse travel.

### Direct address / monologue / talking head (`direct_address`, evidence: inferred)
| Beat | % | Size | Angle | Lens | Move | DOF | Cut |
|---|---|---|---|---|---|---|---|
| Hook | 15 | MCU | eye | 50 | locked | shallow | mid |
| The point | 60 | MCU | eye | 85 | push | shallow | hold |
| Button | 25 | CU | eye | 85 | locked | shallow | mid |

Shot length 4-8 s. Long take: Yes: a locked or slow-push single take; vary the size every sentence or two for 9:16 retention. Example: First Person (Errol Morris, Interrotron). Mistakes: eyes drifting off-lens, static framing for 60 s.

### Group scene / argument at a table (`group`, evidence: mixed)
| Beat | % | Size | Angle | Lens | Move | DOF | Cut |
|---|---|---|---|---|---|---|---|
| Establish seating | 20 | WS | high | 28 | locked | deep | hold |
| Build, switching the dominant speaker | 60 | OTS | eye | 35 | orbit | shallow | mid |
| Break or silence | 20 | MCU | eye | 50 | locked | shallow | hold |

Shot length 1-4 s. Long take: Yes: a slow orbit around the table (inferred). Example: Jaws and E.T. dinner scenes (snippet). Mistakes: crossing the line without a cutaway, losing who sits where.

### Stealth / sneaking / heist (`stealth`, evidence: inferred)
| Beat | % | Size | Angle | Lens | Move | DOF | Cut |
|---|---|---|---|---|---|---|---|
| Plan / approach | 25 | WS | high | 28 | follow | deep | hold |
| The obstacle | 50 | INSERT | eye | 85 | push | shallow | mid |
| Near detection | 15 | MCU | eye | 135 | locked | shallow | hold |
| Escape | 10 | WS | eye | 28 | handheld | deep | short |

Shot length 1-5 s. Long take: Yes: a follow-behind move is suspenseful (inferred). Example: Mission Impossible vault (no shot breakdown found). Mistakes: over-cutting so the silence cannot be felt.

### Transformation / magic / VFX moment (`transformation`, evidence: inferred)
| Beat | % | Size | Angle | Lens | Move | DOF | Cut |
|---|---|---|---|---|---|---|---|
| Before state | 40 | MS | eye | 50 | locked | shallow | hold |
| The change | 20 | MS | eye | 50 | push | shallow | hold |
| After state + reaction | 40 | MCU | eye | 85 | locked | shallow | hold |

Shot length 2-5 s. Long take: Yes: a locked or slow-push camera lets the change be the movement. Example: none sourced. Mistakes: moving the camera so much the effect cannot be read.

### Crowd / spectacle scale (`crowd`, evidence: mixed)
| Beat | % | Size | Angle | Lens | Move | DOF | Cut |
|---|---|---|---|---|---|---|---|
| Wide scale | 50 | EWS | high | 18 | crane | deep | hold |
| Human-scale detail | 30 | MCU | eye | 85 | locked | shallow | mid |
| Reaction | 20 | CU | eye | 85 | locked | shallow | hold |

Shot length 3-5 s. Long take: Yes: a crane or drone move. Example: Lawrence of Arabia (distant speck held long). Mistakes: staying wide the whole time (no emotional anchor).

### Decision moment (`decision`, evidence: inferred)
| Beat | % | Size | Angle | Lens | Move | DOF | Cut |
|---|---|---|---|---|---|---|---|
| Pressure | 50 | MCU | eye | 85 | push | shallow | hold |
| The pause | 30 | CU | eye | 100 | locked | shallow | hold |
| The choice action | 20 | INSERT | eye | 50 | locked | shallow | short |

Shot length 2-6 s. Long take: Yes: one unbroken slow push. Example: none sourced. Mistakes: explaining the decision in dialogue instead of the look.


### Sources for sections 0 and 8
Videomaker (dynamic chase scenes; emotional justification of shot choices) · PremiumBeat (how to film a car chase; product shots) · NoFilmSchool (horror camera, horror angles, good establishing shot, Edgar Wright physical comedy, Spielberg shot length) · ShotZero (jump scare setup) · Stephen Follows / Cinemetrics (ASL by genre: action 4 s, adventure 5.1, sci-fi 6.2, drama 14.8, horror 15.7, unreliable) · StudioBinder (reaction shot; angles; extreme wide) · ASC shot craft (where do you put the camera) · Wikipedia Interrotron.
Gaps: no source gives lens mm or per-shot seconds for most types; the product pacing numbers come from AI-vendor blogs; transformation, decision and stealth are essentially inferred; no comedy ASL exists.

## 9. Whole-video structure templates (21; any idea, any length)
The scene-type library (section 8) says HOW TO SHOOT a beat; these say HOW TO ARRANGE a whole short. Pick a template by the job (sell, explain, tell, joke, scare, tease), time it with `python3 -I tools/shotplan.py --template <key> --duration <s>`, then give each segment a scene recipe. Percentages are mostly inferred (only the 30/45 s ad splits from Benly are converted from source seconds); beat roles and orders are sourced. Cut class: LH long hold (>4 s), MC medium cuts (2-4 s), RC rapid cuts (<2 s).

| Template | Best for | Segments (% , energy, cut) | Scaling | Mistakes | Evidence |
|---|---|---|---|---|---|
| `pas` PAS: Problem, Agitate, Solution | 15-30 s pain-point ads | Problem 17% H RC; Agitate 43% M MC; Solution 23% M MC; CTA 17% M LH | 15 s: hook and CTA under 2 s each, middle compressed. 60 s: add proof before the CTA. 90 s: use problem_solution instead. | skipping the agitate beat | mixed (30 s seconds sourced, converted to %) |
| `aida` AIDA: Attention, Interest, Desire, Action | 30-60 s considered purchases | Attention 11% H RC; Interest 29% M MC; Desire 38% H MC; Action 22% M LH | 30 s: compress Interest and Desire. 15 s: drop Interest. 60-90 s: stretch Desire with testimonials. | a slow Attention beat; TikTok wants the proposition within 3 s | mixed (45 s seconds sourced, converted) |
| `bab` BAB: Before, After, Bridge | transformations: fitness, home, beauty | Before 27% M MC; After 40% H MC; Bridge 23% M MC; CTA 10% M LH | 15 s: Before as a 2 s flash, After first (reverse). 60 s: add a time-lapse middle. | no visible difference between before and after | mixed |
| `ugc` UGC testimonial flow | 21-45 s social ads | Personal hook 13% H MC; Problem / context 27% M MC; Discovery / product 33% M MC; Result / proof 17% H MC; Recommendation 10% M LH | 15 s: drop Problem. 60 s: add a second proof beat. | a polished brand look; TikTok recommends real people, DIY feel | mixed |
| `demo` Product demo | SaaS, gadgets, 30-60 s | Feature hook 17% H RC; Walkthrough 43% M MC; Differentiation 20% M MC; Social proof + CTA 20% M LH | 15 s: hook + one feature + CTA. 60 s: two features. | walking through the UI before the hook | mixed |
| `tiktok_native` TikTok native: hook, selling points, CTA | 15-30 s native-feel ads | Hook with value proposition 15% H RC; USP stack 65% M MC; CTA 20% M LH | Hook within 3 s, whole hook window 6 s; on-screen text 5-10 words/s. | slow intro; muted-unfriendly (use sound) | sourced order, % inferred |
| `hook_story_offer` Hook, story, offer | creator-style promos | Hook 10% H RC; Story / demonstration 60% M MC; Offer 20% M MC; Loop-back CTA 10% M LH | 15 s = 2/9/3/1 s. 90 s: add a second proof story. | an offer with no story | inferred |
| `reverse` Reverse structure (payoff first) | transformation, cooking, makeover, any result-first idea | Payoff flash 5% H RC; Setup 25% M MC; Process 50% H RC; Full reveal 20% H LH | 15 s: 1 s flash, 4 setup, 6 process, 4 reveal. Longer: more process steps, same flash. | the flash and the final reveal being identical | mixed |
| `problem_solution` Problem to solution explainer | 30-90 s explainers | Hook claim or question 8% H RC; Why it matters 17% M MC; Mechanism in 2-3 steps 50% M MC; Proof or number 15% M MC; Takeaway / CTA 10% L LH | 15 s: keep one step. 90 s: three steps with one cutaway each. | burying the payoff (a payoff at 15-20 s reportedly loses about 70% of viewers, weak source) | inferred |
| `curiosity_loop` Curiosity-gap loop explainer | facts and why-does-X-happen | Open question 10% H RC; Context 20% M MC; Partial answer 30% M MC; Complication 20% H MC; Answer + new question 20% M MC | The last beat loops back to the first frame. | answering fully in the first half | inferred |
| `micro_story` Micro four-beat story | 30-90 s story shorts | Hook image 5% H RC; Catalyst 15% M MC; Midpoint turn 25% H MC; Low point 20% L LH; Finale 25% H MC; Final image 10% L LH | 15 s: catalyst, low, finale at 5/5/5. 90 s: add a debate beat before the midpoint. Full Save the Cat (15 beats) is overkill under 5 min. | beats that cost more shots than they give | beats sourced, % inferred |
| `freytag` Freytag pyramid (short-form scaled) | story with a clear rise and fall | Exposition 10% L LH; Rising action 50% M MC; Climax 15% H RC; Falling action 15% M MC; Denouement 10% L LH | 15 s: merge exposition into the first rising shot. | a long falling action; shorts lose the viewer after the climax | inferred (source gives no %) |
| `cold_open_loop` Cold open + loop | series-style shorts and horror | Cold open mini-scene 20% H RC; Title or sting 5% M LH; Body 65% M MC; Return to the opening image 10% L LH | Loop: match the last frame, movement and sound to the first; repeat the idea, not the sentence. | a visible jump at the loop point | inferred |
| `rule_of_three` Rule of three (escalating gag) | 15-30 s comedy | Setup beat 30% M MC; Pattern beat (heightened echo) 30% M MC; Subversion / punchline 25% H RC; Button / tag 15% M LH | 15 s = 4/4/5/2 s. 60-90 s: two or three rounds of three, then a callback. | only two items (no pattern) or four (boring) | roles sourced, % inferred |
| `sitcom_gag` Sitcom gag + tag | self-contained jokes | Gag setup 20% M MC; Escalation 55% M MC; Tag 25% M LH | 15 s: skip the tag, end on the punchline. | tag that explains the joke | inferred |
| `jumpscare` Build, release, aftermath (jump-scare short) | 15-60 s horror | Normal / anomaly 10% L LH; Slow build 60% L LH; Release scare 5% H RC; Lingering aftermath / cliffhanger 25% L LH | 15 s: build 8-9 s, scare 1 s, aftermath 4 s. Shorts have no room for a slow build: one problem, escalated, abrupt end. | predictable scare timing; show the monster fully | mixed (two sources conflict: slow build vs compressed) |
| `trailer` Hollywood trailer (three acts + sting) | 30-90 s teasers, game trailers | Cold open 7% H RC; Act one lull 20% L LH; Act two complication 30% M MC; Act three escalation 25% H RC; Silence / cut to black 3% L LH; Title card 8% M LH; Stinger 7% M LH | 30 s: act one becomes one shot. 15 s: hook, 5 s montage, title, sting. Never resolve the story. | resolving the story | structure sourced, % inferred |
| `montage` Montage (time, travel, progress) | time compression, travel, comedy | Anchor shot 10% M LH; Accelerating run 70% H RC; Payoff / reveal shot 20% H LH | Shot length shrinks through the run; cut on the music beat. | even cutting with no rhythm; mixed screen direction | structure sourced, % inferred |
| `music_video` Music video / chorus-driven cut | music-driven shorts, mood edits | Intro 10% L LH; Verse 30% M MC; Chorus 30% H RC; Bridge 10% L LH; Final chorus 20% H RC | 15 s: one chorus only. | constant rapid cutting with no breathing room | mixed |
| `travel_ladder` Travel reveal ladder | travel, places | Stunning reveal frame 8% H LH; Montage ladder 60% H RC; Hero moment 20% H LH; Loop-back to the first frame 12% L LH | 15 s: reveal, 3-4 quick cuts, hero. | same shot size all the way | inferred |
| `product_reveal` Product reveal | product launches | Teaser flash 10% H RC; Detail macro cuts 40% M MC; Use in context 30% M MC; Hero + CTA 20% M LH | 15 s: teaser, two details, hero. | hiding the product until the last second | inferred |


**Short-form numbers** (weak sources; treat as anecdote): hook: proposition within 3 s, hook window 6 s (TikTok official); 1.4-2.3 s scroll decision (weak, author data). Text: 5-10 words/s on screen (TikTok); narration about 2.5-3.3 words/s. Shot length: no sourced ASL for viral shorts; TV ads under 2 s per shot in 1991 (MacLachlan and Logan); our daily cap 2.5 s. Loops: no official guidance; match last frame, motion and sound to the first. Length: under 1 min averages 52% engagement (Wistia); a payoff buried at 15-20 s loses about 70% of viewers (weak).

**Rules of thumb across templates**: high energy and a short cut at the open, a long hold or low energy at the end (PAS, BAB, trailer, horror all do it); proposition or pattern interrupt in the first 1.5-3 s; at 15 s drop the middle segment, at 90 s add a proof or a second round; the `shotcheck` cap (avg 2.5 s) matches the 2-3 s creator anecdote and the 1991 TV figure but has no direct source for modern shorts.

**Gaps**: no measured shot length for viral shorts; no official loop guidance; Save the Cat (15 beats, positions 1/9/11/23/27/50/68/77/100% of a feature) is only worth using as the 4-beat `micro_story` under 5 minutes; Benly lift figures (e.g. PAS +18-28%) are unsourced vendor claims. Sources: Benly, TikTok creative best practices, Opus, dev.to hook science, Wistia, StudioBinder (cold open, Freytag, montage, trailer), NoFilmSchool (rule of three), CapCut loops, hackernoon (micro story), accesscreative and CineD (horror shorts).
