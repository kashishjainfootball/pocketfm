"""One folder per article project: projects/<id>/{article.json, summary.json, screenplay.json, storyboard.json, panels/, video/, ...}."""
import json
import re
import hashlib
from pathlib import Path
from .config import PROJECTS_DIR


def project_id(url: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", url.rstrip("/").split("/")[-1].lower()).strip("-")[:60] or "article"
    return f"{slug}-{hashlib.sha1(url.encode()).hexdigest()[:6]}"


def pdir(pid: str) -> Path:
    if not re.fullmatch(r"[a-z0-9-]{1,80}", pid):
        raise ValueError("bad project id")
    d = PROJECTS_DIR / pid
    d.mkdir(parents=True, exist_ok=True)
    return d


def save(pid: str, name: str, data) -> Path:
    p = pdir(pid) / name
    p.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return p


def load(pid: str, name: str, default=None):
    p = pdir(pid) / name
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def exists(pid: str, name: str) -> bool:
    return (pdir(pid) / name).exists()


def clear_after(pid: str, step: str):
    """When an earlier step changes, later outputs are stale: remove them."""
    order = ["summary", "screenplay", "storyboard", "video"]
    files = {
        "summary": ["summary.json"],
        "screenplay": ["screenplay.json", "screenplay.pdf"],
        "storyboard": ["storyboard.json", "storyboard.pdf"],
        "video": ["video.mp4", "captions.srt", "video_manifest.json"],
    }
    for later in order[order.index(step) + 1:]:
        for f in files[later]:
            p = pdir(pid) / f
            if p.exists():
                p.unlink()
