# Storyboard fan-out (the author's multi-sheet method, adapted)

His Claude instruction (blog, Step 1): "Use Higgsfield MCP and Seedream 5.5 to create eight separate black-and-white storyboard sheets for <project>. Generate one sheet per call, in 16:9. Use clean pencil/ink drawings, simple grayscale shading, numbered panels and clear compositions. Keep the same character, room layout and props throughout." + STORY AND CONTINUITY block + one SHEET block per call + "Keep every camera angle and action in this order. No color, extra characters, decorative captions or invented scenes. Return all eight sheets in sequence."

Why it yields many detailed images:
1. It is an instruction to Claude, not one image prompt. Claude fans out N independent `generate_image` calls (use `generate_image_batch`), one sheet each, so every sheet gets full model attention.
2. The detail was decided earlier: the prompt-writer skill had already split the story into generations and shots. The sheets restate those shots 1:1 (global shot numbers, skipped numbers preserved).
3. Every call repeats the STORY AND CONTINUITY block (each generation has no memory): character + wardrobe, room geography (what is left/right of what), prop rules (cap stays attached, gel transparent), handedness, state-change rules, who must stay on which side.
4. Each panel line = camera size/angle + action + one rule ("He must not turn the program dial", "Keep Mike on the left"). Constraints live in the panel line.
5. No references needed: the storyboard checks composition, not identity.

Our template (one call per sheet, ≤ 5 panels, fan out with generate_image_batch):
```
SHEET PROMPT n of N
Create a black-and-white storyboard sheet. 16:9, <k> numbered vertical/horizontal panels with thin borders, numbered above each panel. Clean pencil/ink drawings, simple grayscale shading. Same man, room and props in every panel.
STORY AND CONTINUITY (identical in every call): <hero + wardrobe (tone words) · room geography · prop rules + mechanisms · handedness · facing direction in wides · state changes across cuts · no camera/tripod/crew in any panel · no text/screens>
PANEL <id> — <size + angle + height>. Start: <state>. Action: <physical order>. End: <state>. Rule: <the one thing that must hold>.
...
Keep every camera angle and action in this order. Exactly the hands each panel needs. No colour, extra characters, captions or invented scenes.
```
Cost: Seedream 5.5 = 1.5 cr per sheet; GPT Image 2.6 = 0.75 (quote; untested for storyboards).
