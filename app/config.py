"""Settings, read from environment variables (or a .env file in the repo root)."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_dotenv():
    env = ROOT / ".env"
    if not env.exists():
        return
    for line in env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_dotenv()

ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
CLAUDE_MODEL = os.environ.get("CLAUDE_MODEL", "claude-opus-5-5")
PROJECTS_DIR = Path(os.environ.get("PROJECTS_DIR", ROOT / "projects"))
MODELS_DIR = Path(os.environ.get("MODELS_DIR", ROOT / "models"))
KOKORO_VOICE = os.environ.get("KOKORO_VOICE", "af_heart")
TARGET_WPM = 140
FPS = 24
MUSIC_DB_UNDER_VOICE = 19.5          # screenplay rulebook v0.3
HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", "8000"))

PROJECTS_DIR.mkdir(parents=True, exist_ok=True)
MODELS_DIR.mkdir(parents=True, exist_ok=True)
RULEBOOKS = ROOT / "app" / "rulebooks"
