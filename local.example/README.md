# local.example

Template for `local/`, the per-person folder. Copy it once: `cp -r local.example local`. The skill `onboard-harness` does this and fills it in.

`local/` is gitignored. It holds one person's taste, brand, cast and keys. Never commit it, never send it back to the owner (the doctor report is the only file that travels).

| File | What it is |
|---|---|
| `harness.toml` | Paths, studio, comment inbox, your name. Every key `tools/hconf.py` reads. |
| `taste/taste.json` | Your taste in numbers: limits, pace, look, voice, no-go, power level. Read by the tools. |
| `taste/profile.md` | One page, in words, about your taste. |
| `taste/history.jsonl` | Created by the skills. One line per change, never edited. |
| `brand/brand.json` | Brand name, domain, how it is pronounced. |
| `brand/index.json` | Map from asset ids to files. Only needed for level 3 hologram end cards. |
| `cast/` | People who appear in your videos. |

Never commit or share: `.env` (API keys), `local/`, anything in `cast/`, `~/.daily-harness/` ledgers.
