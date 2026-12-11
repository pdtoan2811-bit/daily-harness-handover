#!/usr/bin/env bash
# bootstrap.sh - one command to make this harness work on a new machine (Linux / macOS; Windows via WSL).
#   bash bootstrap.sh            install everything needed for level 0 (0-credit dailies) + the comment-mode Studio
#   bash bootstrap.sh --no-studio   skip the Studio build (about 1 GB, 5-10 min); review page + inbox still work
#   bash bootstrap.sh --extras   also the VFX/3D python envs (level 3)
# Safe to re-run. Nothing outside $HARNESS_HOME (default ~/.daily-harness) and this folder is written. No sudo.
set -euo pipefail
cd "$(dirname "$0")"
HOME_DIR="${HARNESS_HOME:-$HOME/.daily-harness}"; UPSTREAM_TAG="v0.8.147"
STUDIO=1; EXTRAS=0
for a in "$@"; do case "$a" in --no-studio) STUDIO=0;; --extras) EXTRAS=1;; esac; done
say() { printf '\n== %s\n' "$*"; }
need() { command -v "$1" >/dev/null 2>&1 || { echo "MISSING: $1  ->  $2"; MISSING=1; }; }
MISSING=0
say "1/6 prerequisites"
need python3 "install Python 3.11+ (python.org or your package manager)"
need node "install Node 22+ (https://nodejs.org)"
need npm "comes with Node"
need ffmpeg "Linux: sudo apt install ffmpeg   macOS: brew install ffmpeg"
need git "install git"
[ "$MISSING" = 0 ] || { echo "Install the missing tools above, then re-run: bash bootstrap.sh"; exit 1; }
python3 - <<'PY' || { echo "Python 3.11+ required"; exit 1; }
import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)
PY
node -e 'process.exit(+process.versions.node.split(".")[0] >= 22 ? 0 : 1)' || { echo "Node 22+ required (found $(node -v))"; exit 1; }

say "2/6 folders"
mkdir -p "$HOME_DIR"/{state,venvs,cache,bin}
[ -d local ] || { cp -r local.example local && echo "created local/ from local.example/ (your per-person settings; gitignored)"; }
[ -f .env ] || { cp .env.example .env && chmod 600 .env && echo "created .env (add your keys later; level 0 needs none)"; }

say "3/6 python packages for the free tools"
python3 -m venv "$HOME_DIR/venvs/core"
"$HOME_DIR/venvs/core/bin/pip" -q install --upgrade pip
"$HOME_DIR/venvs/core/bin/pip" -q install -r requirements.txt
# Make `python3` mean this env for Claude Code (its shell does not keep activations) and for your terminal (source ./activate.sh).
cat > activate.sh <<ACT
# source this in a terminal: puts the harness python first and sets HARNESS_HOME
export HARNESS_HOME="$HOME_DIR"; export PATH="$HOME_DIR/venvs/core/bin:\$PATH"
ACT
mkdir -p .claude
python3 - "$HOME_DIR" <<'PY'
import json, os, sys
home = sys.argv[1]; f = ".claude/settings.local.json"
d = json.load(open(f)) if os.path.exists(f) else {}
e = d.setdefault("env", {}); e["HARNESS_HOME"] = home
cur = e.get("PATH", "${PATH}"); b = os.path.join(home, "venvs/core/bin")
if b not in cur: e["PATH"] = b + ":" + os.environ["PATH"]
json.dump(d, open(f, "w"), indent=1); print("wrote", f, "(machine-specific, gitignored)")
PY

say "4/6 speech-to-text env (cutqa, transcribe)"
if [ ! -x "$HOME_DIR/venvs/asr/bin/python" ]; then
  python3 -m venv "$HOME_DIR/venvs/asr" && "$HOME_DIR/venvs/asr/bin/pip" -q install faster-whisper || echo "WARN: asr env failed; captions QA will be skipped"
fi
if [ "$EXTRAS" = 1 ]; then
  say "4b extras (level 3: tracking + matting)"
  python3 -m venv "$HOME_DIR/venvs/cv" && "$HOME_DIR/venvs/cv/bin/pip" -q install opencv-python-headless numpy
  python3 -m venv "$HOME_DIR/venvs/rembg" && "$HOME_DIR/venvs/rembg/bin/pip" -q install rembg onnxruntime scipy pillow
fi

say "5/6 Studio with comment mode (Hyperframes $UPSTREAM_TAG + vendor/hyperframes-comments.patch, Apache-2.0)"
if [ "$STUDIO" = 1 ]; then
  SRC="$HOME_DIR/studio-fork"
  if [ ! -d "$SRC/packages/cli/dist" ]; then
    if [ ! -d "$SRC/.git" ]; then
      git clone --depth 1 --branch "$UPSTREAM_TAG" https://github.com/heygen-com/hyperframes "$SRC"
      git -C "$SRC" apply "$PWD/vendor/hyperframes-comments.patch"
    fi
    ( cd "$SRC"
      if ! command -v bun >/dev/null 2>&1; then
        npm install --prefix "$HOME_DIR/bin/bunpkg" bun >/dev/null
        export PATH="$HOME_DIR/bin/bunpkg/node_modules/.bin:$PATH"   # the workspace scripts call plain `bun`
      fi
      bun install
      bun run --filter '@hyperframes/{parsers,lint,studio-server}' build
      bun run --filter @hyperframes/core build
      bun run --filter '@hyperframes/{engine,producer,player,studio}' build
      bun run --filter @hyperframes/cli build )
  fi
  echo "studio build: $SRC"
else echo "skipped (--no-studio)"; fi

say "6/6 check"
python3 -I tools/doctor.py || true
cat <<MSG

Next:
  1. Open this folder in Claude Code and say:  "onboard me"   (the onboard-harness skill takes about 15 minutes)
  1b. Start the Project Hub:  python3 -I tools/hub.py serve   ->  http://127.0.0.1:8780
  2. Add provider keys to .env only when you want that power level (see .env.example).
MSG
