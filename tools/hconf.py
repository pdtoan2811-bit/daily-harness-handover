"""hconf.py - the ONE place that knows where things live on this machine. Every tool imports it; no tool hard-codes ~/ paths.

  import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # tools run with -I, so add the path
  import hconf; hconf.HFGEN, hconf.secret("ELEVENLABS_API_KEY"), hconf.venv_py("asr") ...

Precedence for every setting: environment variable > local/harness.toml > default below.
Per-machine state (venvs, ledgers, model cache, the studio build) lives in HARNESS_HOME (default ~/.daily-harness), never in the repo.
Per-person content (taste, cast, brand, keys, projects) lives in <repo>/local/ and <repo>/.env (both gitignored).
"""
import os, sys, shutil, pathlib
try: import tomllib
except ImportError: tomllib = None

ROOT = pathlib.Path(__file__).resolve().parent.parent
LOCAL = ROOT / "local"
_cfg = {}
_f = LOCAL / "harness.toml"
if tomllib and _f.exists():
    try: _cfg = tomllib.loads(_f.read_text())
    except Exception as e: print(f"hconf: bad local/harness.toml ({e}); using defaults", file=sys.stderr)

def get(section, key, default=None, env=None):
    if env and os.environ.get(env): return os.environ[env]
    v = _cfg.get(section, {}).get(key)
    return default if v in (None, "") else v

def _p(v): return pathlib.Path(os.path.expanduser(str(v)))

HOME = _p(get("paths", "home", "~/.daily-harness", "HARNESS_HOME"))     # machine state
STATE = HOME / "state"                                                    # ledgers + usage logs (was $HARNESS_HOME/state)
VENVS = HOME / "venvs"
CACHE = HOME / "cache"
BIN = HOME / "bin"
for _d in (STATE,):
    try: _d.mkdir(parents=True, exist_ok=True)
    except OSError: pass

HFGEN = ROOT / "tools" / "hfgen.mjs"                                      # vendored spend guard
HF_LEDGER = pathlib.Path(os.environ.get("HF_LEDGER") or STATE / "higgsfield-usage.jsonl")
os.environ.setdefault("HF_LEDGER", str(HF_LEDGER))
os.environ.setdefault("HARNESS_STATE", str(STATE))

def venv_py(name):
    """python of ~/.daily-harness/venvs/<name> (asr, cv, rembg, song). Path only; doctor installs them."""
    return str(VENVS / name / ("Scripts/python.exe" if os.name == "nt" else "bin/python"))

def have_venv(name): return os.path.exists(venv_py(name))

def secret(name, required=True):
    """env var, then <repo>/.env, then local/.env, then HARNESS_HOME/.env. Never printed, never logged."""
    if os.environ.get(name): return os.environ[name]
    for f in (ROOT / ".env", LOCAL / ".env", HOME / ".env"):
        if f.exists():
            for line in f.read_text().splitlines():
                if line.startswith(name + "="): return line.split("=", 1)[1].strip().strip('"').strip("'")
    if required: sys.exit(f"missing {name}: put it in {ROOT/'.env'} (see .env.example) or export it. Run: python3 -I tools/doctor.py")
    return None

def blender():
    return get("tools", "blender", None, "BLENDER") or shutil.which("blender") or str(HOME / "apps" / "blender" / "blender")

DEPTH_MODEL = CACHE / "depth" / "da2s.onnx"
SONG_PY = venv_py("song")
STUDIO_FORK = _p(get("studio", "cli", str(HOME / "studio-fork" / "packages" / "cli" / "bin" / "hyperframes.mjs"), "HF_STUDIO_CLI"))
PUBLIC_HOST = get("studio", "public_host", "", "HARNESS_PUBLIC_HOST")    # e.g. my-box.LAN/VPN.ts.net; empty = local only
BIND = get("studio", "bind", "127.0.0.1", "HARNESS_BIND")                 # 0.0.0.0 only behind your own auth/VPN
INBOX_PORT = int(get("comments", "inbox_port", 3055, "HARNESS_INBOX_PORT"))
COMMENT_MODE = get("comments", "mode", "file", "HARNESS_COMMENT_MODE")    # file | claude
OWNER = get("profile", "name", "you", "HARNESS_OWNER")                    # how messages address the person
BRAND_DIR = LOCAL / "brand"                                               # brand.json + assets (replaces the studio brand index)
KIT_ROOT = _p(get("paths", "design_kit", str(LOCAL / "design-kit"), "HARNESS_KIT"))
TASTE = LOCAL / "taste" / "taste.json"

def taste(key, default):
    """a number/string from local/taste/taste.json (written by the onboard-harness skill); default = today's house value."""
    import json
    try: return json.loads(TASTE.read_text()).get(key, default)
    except Exception: return default

def url_for(port, path=""):
    host = PUBLIC_HOST or "127.0.0.1"
    return f"{'https' if PUBLIC_HOST else 'http'}://{host}:{port}{path}"

_BRAND_DEFAULT = {"name": "Acme", "domain": "acme.example", "say_as": "ack-me", "accent": "#d4a017", "caption": ""}
def brand():
    """the product brand from local/brand/brand.json {name, domain, say_as, accent, caption}; defaults are the neutral placeholder."""
    import json
    b = dict(_BRAND_DEFAULT)
    try: b.update({k: v for k, v in json.loads((BRAND_DIR / "brand.json").read_text()).items() if v not in (None, "")})
    except Exception: pass
    return b
