# DIGEST: dialogue and screenwriting for a 30-45 s AI short

the owner 2026-12-05: "the dialogue is really weird ... dialogue and screen writing is our weakness. We got good idea and
topic but deliver it in the way people can engage and also visually engaging. Go research."
Sources: `research/dialogue/01-craft.md` (Mamet, Sorkin, McKee, Pinter; The Dark Knight, Inglourious Basterds, Usual
Suspects), `02-shortform.md` (microdramas, Liquid Death "traffic stop" AI ad, Higgsfield AI drama, caption studies),
`03-ai-video-dialogue.md` (Seedance / Veo / Kling / Sora dialogue guides), `04-visual.md` (Meta Reels 2025, TikTok
2025, Apple "Welcome Home", Hitchcock, Dark Knight blocking). Links and dates live in those files; single-source items
are flagged there. Nothing found measures 30-45 s narrative shorts directly: the numbers below are craft and platform
guidance, not tested on our pipeline yet.

## What went wrong (an earlier project, measured with tools/transcribe.py)
- Take A said "No comment. He won't talk. His store will. Now." in 3.5 s: three speakers, two rooms, lines 15 s apart
  in the story. Takes were grouped by camera setup, so each take spoke lines from different moments back to back.
  No source recommends that; every model guide says one speaker, one line per shot, cut on the speaker change (03).
- Shots were cut first (1.5 s) and lines squeezed in. Lines need about 0.4 s a word + 0.3 s, and lip sync needs a
  floor of slack (01 rule 18, 03 rule 5).
- The lines were taglines that answer questions nobody asked on screen ("Exactly. Public." "Your store already told
  me." "Everything's public."). Three lines carried the same idea; nobody resisted with a reason; the scene ended on a
  goodbye ("Next time.") (01 dissection 5).

## The method (in this order)
1. **Want, before any line (Mamet's three questions).** One sentence: "<hero> needs ___ from <opponent> before ___,
   or else ___." The deadline is visible (a clock, a knock). If the blank is "to look smart", there is no scene.
2. **Write the talk as one continuous scene first, listen-only.** A radio play: no shots yet. A stranger who only
   HEARS it must follow who wants what and who won. Then add the picture.
3. **Every line is a move.** Label each line with its verb (bait, corner, deflect, concede, feed, turn). A line with
   no verb is cut. The opponent resists WITH A REASON at least once ("Ads are public. Everyone runs ads."), and the
   hero's first tactic fails.
4. **Shape.**
   - Budget: 45-75 spoken words, 6-12 lines.
   - Median line about 4 words. At most one line over 15 words, and it belongs to whoever is winning.
   - Two people carry the conflict. A third voice is a short interruption only (the owner: a cue, never narration).
   - Alternate speakers on every line, so it's clear who speaks.
   - At least one 1-3 word feed line ("Which is?"). One cut-off line. One written silence (an action beat of 1-2 s)
     right before the turn.
5. **Plant and pay off with his own words.** The turn line reuses a word the opponent said in the first third, with
   a new meaning (Landa, the Joker). The last line re-reads the first (loop). Taglines: at most one, and only as the
   answer to a question already asked on screen.
6. **Plain situation by second 8, said through a prop.** A plain question plus an object (the case, a number on a
   photo). No "as you know", and nobody tells someone what they already know.
7. **The picture carries half the sentence.**
   - Order: reaction, object, reaction.
   - Props are the argument: one fact per photo, readable on a phone.
   - Power is told by height, shot size and who moves.
   - The product is the CAUSE of the reveal, never a speech about it.
   - Brand cue in the first 5 s (the yellow sphere); the brand on screen 25 % of the time or less.
   - Every key beat works muted: one on-screen number per beat, captions in short chunks inside the safe zone.
8. **End on the turn or one button line, 1-2 s earlier than feels safe.** No goodbye.

## Rich, not plain (the owner 2026-12-06: round-2 bench "weird dialogue", "too plain - need rich and interesting dialogue", "dialogue skills need upgrade"; source 05)
The structure rules above made the lines correct and flat: every line carried plot and nothing else. Add these
before the verbs.
1. **Two beliefs that clash** (`BELIEF: <who>: ...`, dialcheck enforces). Take them from `ideas/cast/CAST.md`:
   he believes nobody checks, she believes everything can be checked. Each line argues the belief, not the plot.
2. **Talk in the world's own language and mean the business.** The spy says "burned", "asset", "handler"; the
   chaser says "rotation", "core", "bust". Every jargon line has a second meaning about the store, so the
   viewer gets the business through the genre without anyone explaining it. The plain business words
   ("ads", "sales", a price) come from the owner reading a number in her ear, and the product is still named
   plainly once or twice (Value first, below); everyone else stays in the genre.
3. **The fingerprint test.** Cover the names: the smiley's lines sound like sales copy, the lead's like quiet
   questions, the owner like numbers said as gossip. A line anyone could say is rewritten.
4. **One line worth quoting per character**, earned by the scene (a twist on a phrase, a callback, a dry joke).
   Not a tagline about the product.
5. **Talk around it.** Let the first exchanges be about something else (the fog, the coffee, his watch) while the
   real fight sits underneath; the subject breaks through at the turn (source 05: the argument happens over
   breakfast).
6. **The opponent is good company.** Give him the best jokes until the turn: a rival who is charming makes her win
   worth watching.
7. **Bench stories use the method too.** A bench idea already carries the WANT, both BELIEFs and verb-tagged lines;
   the 2026-12-06 round skipped it and was marked "weird".

## Delivery (source 05: robotic, staged acting)
- **Thinking pauses:** a "..." where a person hunts for the word or decides to say it. One or two per scene, never
  decoration. Each "..." adds 0.3 s to the shot (shotcheck counts it).
- **One *stressed* word per line at most**, written in the take prompt as `stress "<word>"`.
- **A hand task during the line, reused from a prop already in the scene** (the case handle, the coffee, the
  dial). It needs its I-number like any interaction, so never add a new prop for it. The task makes the pauses
  natural; the key line is said looking UP from it.
- **No instant replies:** the listener reacts first (0.4-0.8 s, already in the shot timing) before the answer.
- **Budget:** delivery notes are short clauses inside the bound prompt's 110-156 words/s; one stress + one task per
  line at most.

## Turning it into takes (Seedance 2.5, in-take voices)
- **Dialogue takes hold 3-4 shots at most** (source 05: more and lip sync drifts), still grouped by continuous
  conversation.
- **180-degree rule inside a conversation:** change height, lens and angle every shot, but keep the camera on one
  side of the line between two talkers; cross it only on a motivated move (someone stands, walks round) or at the turn.
- **Group takes by continuous conversation, in story order.** Never put lines from different moments in one take.
  A speaker in another room (behind the mirror) gets their own take.
- **One speaker per shot.** Cut on every speaker change; the listener's reaction is its own beat.
- **Time the shot from the line:** words x 0.4 s + 0.3 s, plus 0.6-0.8 s before a new speaker. A line never ends in
  the last 0.3 s of its shot.
- **Voice block every take:** name both speaker and listener with screen side, e.g. `@the lead (frame LEFT, to the
  smiley)`. Each character's voice is described on at least two axes (pitch + pace, accent, tone), word for word in
  every group, so B and C sound like A.
- **No-mouth speaker:** speaks only in a shot where nobody else's mouth is visible (his sphere alone, or her back to
  camera), so the model has no other face to lip-sync. This is our inference, untested.
- **After every take:** `python3 -I tools/transcribe.py <slug> <take> --prompt prompts/g_X.md`. It flags RUN-ON,
  LATE/EARLY, FAST, MISSING and CHANGED. Fix the timing before the take goes to review.
- **Post fallback, reported by creators:** export the vocals and fix one voice with ElevenLabs Voice Changer. This
  only works when the lines are separable, which is one more reason for one speaker per shot. Not used without
  the owner say-so (the voice rule is in-take).

## Value first, then the talk (the owner 2026-12-05: "didnt get to what the product can provide ... learn it and test again from step 1")
- Before the story: pull the product's real readings for the subject store (`ecv brief`) and write `VALUE: <what the product gives> -> line <n> (<card>)`, at least 3 (dialcheck enforces). The beats ARE the value: each evidence beat is one thing the product gives (the ad they keep paying for, the estimated top seller and its sales, every price change, where their ads go next), with its real screen right after.
- Name the product in the first two lines, in a plain verb ("the product tracks your store"), and once more on a prediction ("the product says next week..."). The end card says the use ("Know your rival's next move"), not a slogan.
- The turn is the value (the readings added up), not the premise (it's public).
- Two fresh-agent tests, every round: LISTEN (audio only: who wants what, who won) and WATCH (audio + picture beats + on-screen text: what the product gives, how a store owner would use it, where they'd swipe). Score both. Iterate only on lines named by both runs; single-run complaints vary between runs as much as one edit moves the score.
- Length follows the value: `LENGTH: <s>` in the DIALOGUE block scales the word and line budget (1.15-1.9 words per second).

## Checklist (run on the script before approval; two minutes)
1. The want sentence is filled in, and the deadline is visible on screen.
2. Every line has a verb label. The opponent resists with a reason at least once.
3. Rewrite each line as what the speaker means. If it comes out the same sentence, the line is on the nose: rewrite it.
4. A stranger knows where we are, who these people are and the stakes by 8 s.
5. 45-75 words, 6-12 lines, one line over 15 words at most, median about 4.
6. There is one feed line, one cut-off line and one silence right before the turn.
7. The turn reuses his words. The last line re-reads the first. There is one tagline at most.
8. Cover the names: you can still tell who is speaking from the shape of the line.
9. Read it aloud at 2-2.5 words/s with the pauses: it fits, and nothing trips.
10. Muted: one number on screen per beat tells the story.
11. Two BELIEF lines that clash; every line argues one of them.
12. Fingerprints: names covered, each speaker is still obvious; each has one line worth quoting.
13. The genre's own words carry the business; one or two "..." pauses, one stress per line at most.
