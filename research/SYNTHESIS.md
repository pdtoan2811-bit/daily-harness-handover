# Research synthesis — "How I Get Perfect AI Realism in Every Shot (3 Steps)"

Sources (all saved in `research/`):
- Video: https://www.youtube.com/watch?v=1BzzdY-nK9A (Higgsfield AI, 22:46) → `transcript.txt`
- Blog (JS-rendered, extracted via browser): "Make a Realistic AI Commercial Without Wasting Credits" by @adilinthewildtempo → `raw/blog-article.txt`
- The author's two free skills, downloaded and read → `author-skills/`
- Live price checks on the owner's Higgsfield account, 2026-12-03 (estimate only, nothing spent)

## 1. What the author actually does (the real method)

His claim: "3 prompts", 52-second ad, **5,800 credits including every test and fix**. The method is a pipeline, not a prompt:

| Stage | What he does | Tool |
|---|---|---|
| 0 Story | Voice-dictates idea to Claude; Claude + *Prompt Writer skill* splits story into 3 generations (30s / 8s / 25s) by "how much action fits" | Claude |
| 1 Storyboard | 8 B&W pencil sheets, numbered panels, with a **continuity block** (character, layout, prop rules) at the top. Fix camera angles/action here, while it's images | Seedream 5.5 |
| 2 Assets | Character sheet (gray bg, 3 panels: face close-up + front + back; head masked in the centre view). Locations (empty plates, 3/4 angle, geography locked). Props (every state, every angle). Pair-test character×location in video before building more | Soul Cinema (faces, rooms), Seedream 5.5 (objects, edits), GPT Image (towel) |
| 3 Video | One long prompt per scene: ACTIVE REFERENCES → timed shots with START→action→END STATE → audio → HOLD block. Several takes per scene | Seedance 2.5, 16:9, 30s |
| 4 Repair | Don't rewrite prompts for small defects: grab a frame, fix only that detail in an image model, feed it back as a reference bound to exact seconds | Seedream + frame grab |
| 5 Edit | Pick the best *shot* from each take (not the best take). Same planned angles make this possible. Music added manually | Editor |

The 10 ideas that carry the quality (many are only implied in the video):
1. **Storyboard first, in images** — catches angle/action problems for ~pennies.
2. **Start position → action → end state** for every shot; the end state is carried into the next shot (blog's key takeaway).
3. **Assets are the product.** Character sheet / location plate / prop sheet *per state* (towel dull→white, car dirty→clean, cap open/closed, outfit before/after).
4. **Edit an existing sheet for a change** (wardrobe, handedness, colour) — never regenerate from scratch; compare the face to the original before spending video credits.
5. **Reference + text both required.** Image = appearance; text = what happens + critical locks (small text, mechanisms). The reference "role" line says what it defines and what it does *not* inherit ("pose, background and lighting are not inherited").
6. **Transformations happen across a cut**, never on screen (towel, car, cat). Two references + exact second.
7. **Describe mechanisms, not objects** ("flips the hinged lid back, lid stays attached" — not "opens the tube").
8. **Direct the actor with tasks, not emotions** (motive / goal / obstacle / tactic; eye-work as action).
9. **Direct camera and actor separately**; physical dolly vs lens zoom; lock-off = "tripod, no zoom, no crop animation".
10. **Review every take, shot by shot, with sound**, before generating again. Keep the strongest button-press, face reaction, product action — even from a "bad" take.

## 2. Failure catalog — every mistake he hit (this is the "heads-up" list)

IDs are used by `rv-slop-gate` and `tools/preflight.py`. "Catch at" = the cheapest tier where it's detectable (see credit ladder in PLAN.md).

| ID | What went wrong in his run | Root cause | Prevention | Catch at |
|---|---|---|---|---|
| F01 | Fake-feeling acting | Emotion unspecified / adjective-driven | Acting task block; character sheet already smiling carries emotion | Draft |
| F02 | "Artificial" lighting | Light not described in location plate | Describe source, direction, colour temp in plate | Still |
| F03 | Plastic skin in close-ups | **Blown-out highlight on forehead in the asset** carried into video | Inspect face at 200%; reject sheets with clipped highlights; "no clipped highlights" | Still |
| F04 | Pink, cutesy room tint | Location palette not controlled | Pick palette words ("cream, sage, brass"), reject tints early | Still |
| F05 | Hero not striking enough | Generated one candidate | Generate 3, test each × location | Still |
| F06 | **Glowing teeth** in every batch | Prompt said "very white teeth" | Never superlatives for colour. "natural white enamel, no glow/halo/bloom". Tooth shade reference from the sheet. *White in tone, not in exposure* | Still (smile test) |
| F07 | Towel size/texture changing | No prop reference | Prop sheet per object per state | Draft |
| F08 | Fine stripes on pyjamas shimmer ("slop") | High-frequency pattern | Solid matte fabric only; no stripes/checks/tiny logos | Still |
| F09 | Flip-top cap treated as screw cap | Mechanism unspecified; reference showed closed only | Prop sheet shows open+closed; prompt states hinge + "lid stays attached" | Draft |
| F10 | Washer panel text = garbage words | Model invents small text | Keep text out of frame, or real photo ref, or repair the frame and bind it to the exact seconds | Draft |
| F11 | Toothpaste leaking in packshot | Packshot allowed dispensing | Packshot = closed product, static, no dispensing | Draft |
| F12 | Orbiting packshot hides label | Continuous camera move | One small slider move, then hold ≥0.7 s | Draft |
| F13 | **Wrong door / wheel on wrong side** | **Reference (right-hand-drive car) contradicted text**; he rewrote prompts for nothing | Audit every reference for handedness/direction *before* prompting; fix reference first. Reference wins over text | Still |
| F14 | License plate | Unspecified | Exact characters, or blank | Still |
| F15 | Before/after on screen would look fake | — | Two refs, switch across a hard cut | Plan |
| F16 | Action restarting after a cut | No continuity anchor | "Continue the same stroke, same speed" + anchor to room geometry (toward the table) | Draft |
| F17 | Location "plasticky"/unseen angles invented | Front-on plate shows too little layout | 3/4-angle plate, geography locked ("sink centre-left, washer right of sink, mirror brass") | Still |
| F18 | Face conflicts in full-body view | Tiny face in body panel fights portrait | Mask head in centre panel; use portrait panel for face | Still |
| F19 | Too much action in one generation | Overstuffed timeline | One idea per beat, action budget (see rv-seedance-timeline) | Draft |
| F20 | Gaze/eyeline wrong between sidewalk and street | Heights not stated | State eyelines and distances ("4 m, below curb") | Draft |
| F21 | Face drift after wardrobe change | Regenerated | Edit sheet; compare to original | Still |
| F22 | Cat black→white would morph on screen | — | Offscreen, across packshot cut | Plan |
| F23 | Music/voice noise | Default audio | "NO MUSIC", list physical sounds; one spoken line only if needed. Music in post | Draft |
| F24 | Ambiguous camera language | "zoom"/"push" | Physical dolly + fixed focal length + follow focus; lock-off phrased as tripod | Draft |
| F25 | Emotion not carried over cut | End state omitted | END STATE per shot incl. emotion | Draft |
| F26 | "White" object glows/clips | Exposure vs tone | "perfect white in tone, not in exposure; texture readable" | Still |
| F27 | Invented brand text/labels in plates | Model fills blanks | "no text, no logos, no brand names" in every plate | Still |
| F28 | Hand-object interactions (external) | Hands + props are the riskiest category in 2026 reviews | One hand action per beat, in physical order, close-up fixed camera | Draft |
| F29 | Seedance 2.5 "oily" skin on close-ups (external, unverified) | Model quirk | Test early with CU still→draft; matte skin language | Draft |

## 3. What he didn't say (and the gaps this harness fills)

- **He never shows a cheap-draft discipline.** He used Black Friday discounts and brute force. A commenter on his own blog reports Seedance 2.5 480p at 15 credits/5 s vs 80 at 1080p.
- **Draft mode exists in the API.** Higgsfield's `seedance_2_5` has `draft: true` → "480p draft that can be finalized within seven days" via `draft_job_id`; the final "renders the draft's full duration and is billed for it". Dreamina's page says the final reuses prompt, references, seed, aspect ratio, duration and keeps composition "closely aligned" — **not identical**, and it's a fresh render, not an upscale. Draft→final fidelity must be measured (experiment E0 in PLAN.md).
- **Other levers on the same model** (from `models_explore`): `mode: video_extension` (forward/backward), `video_edit`, `start_image`/`end_image` roles (chain shots), up to 30 image refs + 10 video + 10 audio refs, 4–30 s duration, `bitrate_mode`.
- **Seedance 2.0 `mode: fast`, 480p = 15 credits for 15 s** — about 1 credit/second, 3× cheaper than 2.5 draft. Different model, so use only for blocking/timing/camera, not for realism judgement.
- **No pre-flight checking.** Most of his expensive mistakes (F06, F13, F03, F09) were detectable in a still or in text. The harness shifts detection left.
- **No budget ledger.** 5,800 credits is only known at the end.
- **Free:** Claude work (script, storyboard text, prompt linting, reference audits via vision on stills).

## 4. Price table (the owner's account, plan `ultra`, 2,468.77 credits on 2026-12-03)

Seedance 2.5 (estimate_video_cost): 480p = **3 cr/s** (90 for 30 s; draft costs the same), 720p = **7 cr/s** (70 for 10 s), 1080p = **16 cr/s** (480 for 30 s). `generate_audio` does not change the price. Seedance 2.0 fast 480p = **1 cr/s**. Image prices: re-quote with `estimate_image_cost` before any run (author reports Soul Cinema ≈ 1 credit per 8 images; unverified here).

## 5. Open questions to resolve with cheap experiments
- E0: does a 480p draft finalized at 1080p keep the *performance and framing* closely enough to judge from the draft? (cost ≈ 5 s: 15 + ~80 cr)
- E1: is Seedance 2.0 fast 480p predictive enough of 2.5 for blocking? (cost ≈ 5 s each: 5 + 15 cr)
- E2: does 480p show prop-mechanism and text failures reliably, or do they only appear at 720p+?
- E3: do start_image + end_image keyframes reduce take count vs reference-only prompting?
- Verify: Higgsfield says drafts finalize within **7 days**; Dreamina says 14 for its own IDs. Plan for 7.
