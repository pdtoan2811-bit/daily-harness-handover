# DIGEST: no plastic skin (stills → takes)

the owner 2026-12-06: "digest this video to eliminate plastic skin and all - use seedream model for that I heard".
Sources:
- `research/dialogue/05-ai-dialogue-acting.md` (the tutorial; sponsored). It uses Seedream 5 Pro "because it renders
  the texture, skin and hair details of clothes very well". That one sentence is all it says on skin.
- Our own failure log `research/SYNTHESIS.md` F03 / F06 / F18, and skills rv-asset-bible + rv-slop-gate.
- Web, 2026-12-06. Mostly vendor blogs, so single-source and untested here:
  - ByteDance, Seedream 5.0 Pro: https://seed.bytedance.com/seedream5_0_pro
  - Krea, 15 Seedream 5.0 Pro prompts: https://www.krea.ai/blog/15-powerful-seedream-5-0-pro-prompts-for-photorealism-product-shots-portraits-more
  - Atlas Cloud, realistic portraits: https://www.atlascloud.ai/blog/guides/seedream-5-pro-realistic-portraits
  - invideo, waxy skin: https://invideo.io/faq/how-do-you-fix-plasticky-or-waxy-looking-skin-in-ai/
  - NemoVideo, why AI video looks fake: https://www.nemovideo.com/blog/why-ai-videos-look-fake-how-to-fix

## Where plastic skin comes from
1. **The reference still.** Seedance copies the face it's given. A smooth or clipped face on the character sheet
   becomes plastic in every close-up (F03), and **a prompt cannot add back texture the reference doesn't have**
   (invideo).
2. **Light.** Flat, frontal, even light hides pores. Directional, side or back light shows texture and depth
   (invideo and NemoVideo; a vendor claim that matches our F02).
3. **Words.** "Smooth", "flawless", "perfect", "glowing" and superlatives push the model toward beauty-filter skin
   (Atlas; and our F06 glowing teeth from "very white").
4. **Too clean.** No grain, no lens character, over-sharpened edges plus smoothed surfaces: the "AI look"
   (NemoVideo).
5. **Distance.** A small, distant face gets mush, whatever the prompt.

## The fix, in pipeline order
**A. The character sheet (the root).**
- **Model:** test Seedream 5.0 Pro (`seedream_v5_pro`, 2.5 cr at 2k) against the current default, `gpt_image_2_6`
  at high quality (2.0 cr). Seedream 5.5 (`seedream_5_5`, 1.5 cr) is the cheap control. the owner 2026-12-05 A/B
  chose gpt_image_2_6; this re-runs it on skin alone. Pick by looking at 200 %, not by reputation.
- **Ask for skin in visible, observable words:** "visible pores on nose and cheeks, fine vellus hair on the cheek
  and upper lip, faint under-eye texture, slight natural redness around the nose, a few tiny moles, uneven natural
  skin tone".
- **Ban the beauty filter in plain words:** "no skin smoothing, no beauty filter, no airbrushing, no waxy sheen, no
  glossy wet skin, no clipped highlights on forehead, nose or teeth". Never use "smooth", "flawless" or "perfect".
- **Light it like a photo:** one stated key light from the side (e.g. "soft window light from frame left at 45°,
  1.5 m high"), a little fill, no flat ring light. Use matte, not dewy.
- **Camera cues:** "85 mm portrait, f/2.8, natural film grain, slight sensor noise, true-to-life colour".
- **Layout** (the tutorial agrees with our F18): half the sheet is the front portrait, large; the full-body front and
  back views have the face masked, so a tiny face never competes with the big one.
- **QC at 200 %** (rv-asset-bible): pores visible, no clipped highlight, individual teeth, clean hair edges. Reject a
  sheet that fails; edit it, don't re-roll.

**B. The takes (Seedance 2.5).**
- Reference the approved sheet only (the face carries the texture).
- Prompt the light, not "realistic": state the key light's direction, height and colour per room (we already do this
  for rooms, F02). Side light on faces in close-ups.
- In the face-visible shots, add one line: "natural skin texture with visible pores, no smoothing, no waxy sheen".
  It costs about 9 words of the 110-156 words/s budget, so use it only there.
- Give close-ups their own shot. The face should be at least a third of the frame height when texture matters; a
  distant face will not hold texture.

**C. Finishing (free, in the edit).**
- Add a light film grain over the whole cut (around 15-20 % opacity, fine grain) to unify the AI surfaces. NemoVideo
  claims it; it's free to try in Hyperframes.
- No extra sharpening and no denoise pass on faces; both make it worse.

## Test before adopting (proposed; needs the owner OK on credits)
Edit the lead's existing sheet (same face, same layout) with the skin prompt above, in three models side by side,
then judge at 200 %:
| model | credits | why |
|---|---|---|
| seedream_v5_pro (2k) | 2.5 | what the tutorial uses |
| seedream_5_5 (2k) | 1.5 | the newer, cheaper Seedream |
| gpt_image_2_6 high (2k) | 2.0 | current default, now with the skin prompt |
Total ≈ 6 cr. The winner becomes the ASSET default (tools/assetgen.py) and the CAST sheets are re-made once. If
gpt_image_2_6 wins with the new prompt, the prompt was the fix, not the model.

## Result 1 (2026-12-06): Seedream 5.5 only, by the owner pick, 1.5 cr
Edit of `ideas/cast/lead_sheet.png` with the skin prompt → `ideas/cast/_skintest/seedream_5_5-mxbdxxol-3.png`
(2720×1536, 2k). Equal-size face crop: `ideas/cast/_skintest/compare-face.png`.
- **Better:** visible pores and fine texture on the cheeks and nose, faint freckles and uneven tone, the airbrushed
  look gone. Identity held: the same face, hair, bangs and outfit, in the same layout. It is also twice the
  resolution of the old sheet.
- **Not landed:** the side light. It is still near-frontal and even. There is a mild sheen on the nose tip and
  forehead (not clipped), so "matte" was only partly obeyed.
- **Not tested:** whether the texture survives into a Seedance take. That is the real question; it needs one
  short take on the new sheet.
- No A/B against seedream_v5_pro or gpt_image_2_6 with the same prompt (the owner chose 5.5 only), so the prompt's
  share and the model's share are not separated.
