# index.json ids

`index.json` is an object of id -> path (absolute, or relative to `local/brand/`). Needed only for level 3 hologram end cards.

    {
      "scene.endflight": "scenes/endflight.html",
      "logo.lockup-white": "logo/lockup-white.svg",
      "tokens.kit": "tokens/kit.css",
      "font.inter-0": "fonts/Inter-Regular.ttf",
      "font.instrumentserif-4": "fonts/InstrumentSerif-Regular.ttf",
      "font.ibmplexmono-5": "fonts/IBMPlexMono-Regular.ttf"
    }

- `scene.endflight`: the end-card scene.
- `logo.lockup-white`: logo + name, white version, for dark end cards.
- `tokens.kit`: colours and spacing of your design kit.
- `font.<name>-<n>`: the fonts the end card uses; the number is the slot.

Leave it as `{}` if you do not use level 3. Missing ids are reported by `python3 -I tools/doctor.py` as WARN, not FAIL.
