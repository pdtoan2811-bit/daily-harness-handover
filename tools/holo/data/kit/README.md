# kit/: real premium parts behind the hologram pane

Copied (css verbatim) from the design kit your design kit (`local/design-kit`); `kitcheck.py` diffs them against the source.

| Pane layer | Kit part | Source | CSS copied here |
|---|---|---|---|
| lcat, state A, category trend (drawn line + glowing head) | PCrowdFan lit line / median / zero rule / end dot; curve = `spline()` monotone cubic | `src/components/kit/premium/crowd-fan.tsx`, `src/lib/spline.ts` | `css/crowd-fan.css`, `css/fx.css` (`.fx-glow`) |
| lres, state B, campaign results ("flat") | PStat (figures on hairlines, label, note) | `src/components/kit/premium/stat.tsx` | `css/stat.css` |
| lsrch, state C, creator search | PSearchField bar (lens, field, caret) + Initial mark | `src/components/kit/premium/search-field.tsx`, `css/premium/parts.css` (.kp-initial) | `css/search-field.css`, `css/parts.css` |

`tokens.css` = dark-ground token values from `css/tokens.css` (:397+), `styles/premium.css` (--p-a*, dark --p-surface), `css/fx.css`.
One deliberate departure: `--fx-up/--fx-hue` (kit: marketing green) = the hologram amber `#ffb766`, so the pane keeps ONE accent.
The static HTML edition (`ls --html`) printed nothing for these parts, so the markup is a hand-copy of each part's class structure (narrow twin, 640 css px, type scaled up for a phone).
Check: `python3 kitcheck.py` (exit 1 = a pane layer uses a colour or font outside the kit tokens, a claimed class is missing, or a kit source is absent or changed).
