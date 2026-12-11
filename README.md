# Daily short-video harness

A system for one postable short video **every day**, built to run inside Claude Code. It starts at **0 credits**
(Hyperframes motion graphics + real screen captures), has a gated review flow (you approve each stage), and
grows into AI stills, AI video takes, 3D camera reference and VFX only when you unlock them.

New here? Read `HANDOVER.md` first.

## Install (about 15 minutes, once per machine)
Requirements: Linux or macOS (Windows through WSL), Python 3.11+, Node 22+, ffmpeg, git, and [Claude Code](https://claude.com/claude-code).
```bash
# unpack the archive you were given (or: git clone <URL you were given> daily-harness)
cd daily-harness
bash bootstrap.sh              # add --no-studio to skip the 1 GB Studio build, --extras for level-3 VFX envs
python3 -I tools/doctor.py     # PASS/FAIL list with the exact fix for anything missing
```
Then open the folder in Claude Code and say **"onboard me"**. The `onboard-harness` skill interviews you (about 15 minutes) and
writes your taste to `local/` (private to you, never committed).

## The Project Hub (your control room)
`python3 -I tools/hub.py serve` → http://127.0.0.1:8780. One page for every project: the 8 stages with their state, what Claude is doing now,
requests waiting for you (spend and publish asks), credits spent, your comments. **Approve** or **Ask for changes** there; each approval runs
the stage's real checks and then tells Claude to continue. **+ New project** can start from the idea bench. **Full stage review** opens the
detailed reading page for that project, **Open Studio** the comment-mode video preview. Claude updates the Hub with `tools/hubctl.py` (skill
`harness-hub`) and can never approve for you. No calendar or booking: this is production only.

### Look and feel (premium kit)
The Hub uses the same "premium" look as the author's own Studio: dark by default, hairline rings instead of borders, mono kickers, round step chips that glow when a stage waits for you, a glass action bar, pill buttons, light lifts with shadow and dark with glow, one accent for the ask (Approve). It ships as one file, `tools/review-assets/kit-premium.css`, so you do not need the kit. Your own colour: set `accent` (a `#rrggbb` hex) in `local/brand/brand.json` and restart the Hub; text and button-label contrast are derived from it. Light/dark toggle sits at the bottom of the left menu. Refresh from a kit checkout with `python3 -I tools/kitsync.py [KIT_DIR]`. The review page (`review.py`) still uses the older flat pack.

### What the Hub does for you
- **Needs you** (left menu, count in the tab title): one queue of every stage waiting for your review, with the story text or thumbnails right there, the line "approving unlocks X (may spend credits)", and Approve in place; plus spend and publish asks.
- **A stage page** shows the stage's `.md` rendered in place, a gallery of its images and videos (click for a full viewer, Esc to close), the file list, checks, a note box, and the right rail: **Tell the agent** (a note goes to the inbox; with `[comments] mode = "claude"` it starts a run), credits, comments and an **Activity** timeline of you, the agent and the system.
- **⋯ menu**: Hold (pauses the agent), Archive, Abort, each with an optional reason. Approving is off while a project is held.
- **Keys:** ← → walk the stages, ⌘/Ctrl+Enter sends a note (in the note box it asks for changes), Esc closes the viewer.

## How a day works
1. Open the Hub, **+ New project** (pick an idea from the bench or write a title).
2. The stages run **topic → script → prompts → moodboard → 3D → assets → takes → edit**. You read each one (Hub, or the detailed page
   `python3 -I tools/review.py serve <slug>` → http://127.0.0.1:8770) and click Approve or ask for changes.
3. Preview the cut in the Studio with comment mode (`python3 -I tools/studio.py <slug>`): select something in the video,
   press **C**, type a note, **Cmd+Enter**. Notes land in `inbox/INBOX.md` and `projects/<slug>/reviews/comments.jsonl`;
   tell Claude "act on the inbox". (Optional: set `[comments] mode = "claude"` in `local/harness.toml` to have it act automatically.)
4. Post. `taste-evolve` learns from what you approved and rejected.

## Power levels (unlocked one at a time)
| Level | You get | You need |
|---|---|---|
| 0 | 0-credit dailies: Hyperframes graphics, real captures, captions | nothing paid |
| 1 | AI stills and moodboards | Higgsfield CLI login and/or `GEMINI_API_KEY` |
| 2 | AI video takes (Seedance etc.), voice-over, score | Higgsfield credits, `ELEVENLABS_API_KEY` |
| 3 | 3D camera reference (`kit3d`) and hologram VFX | `bash bootstrap.sh --extras` |

**Spending is guarded in code:** `tools/hfgen.mjs` prices a job first, refuses above a cap, and refuses without `--yes`.
Every paid job is also written to `tools/ledger.py` after you approve the count, model and credits.

## Where things live
- This folder = the engine (tools, skills, templates). Update it by pulling a new handover.
- `local/` = **yours**: `harness.toml` (paths, hosts), `taste/` (your taste), `brand/`, `cast/`. Gitignored.
- `.env` = your API keys. Gitignored. Never share it.
- `~/.daily-harness/` (override with `HARNESS_HOME`) = machine state: python envs, ledgers, the built Studio.
- `projects/<date>-<slug>/` = one folder per post. `inbox/` = incoming comments.
- Find anything: `MAP.md`. Rules in force: `LESSONS-CORE.md`. The loop: `PLAN.md`.

## Using it from another device
The Studio and review page bind to `127.0.0.1` by default. To open them from your phone or laptop, put your own VPN or
reverse proxy with authentication in front, then set `[studio] public_host` (and `bind = "0.0.0.0"` only behind that) in
`local/harness.toml`. Do not expose the ports to the open internet: they have no login of their own.

## Licences and rights
- The Studio comment mode is a patch (`vendor/hyperframes-comments.patch`) on [Hyperframes](https://github.com/heygen-com/hyperframes) v0.8.147, Apache-2.0; `bootstrap.sh` builds it from upstream on your machine.
- No music, fonts, faces or brand assets are shipped. Use only people and sounds you have the rights to; no minors' products or faces.
- Provider accounts (Higgsfield, ElevenLabs, Gemini) are yours; their terms and prices apply.
