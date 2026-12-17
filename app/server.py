"""Local web app: python -m app.server, then open http://127.0.0.1:8000"""
import mimetypes
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel
from . import store, jobs, summary, screenplay, storyboard, pdf
from .article import validate_url, fetch_article, NotSherpaArticle
from .config import HOST, PORT, ANTHROPIC_API_KEY, CLAUDE_MODEL
from .video import render as video_render
from .video.tts import VOICES

app = FastAPI(title="Sherpa article to video")
STATIC = Path(__file__).parent / "static"


class UrlIn(BaseModel):
    url: str


class EditIn(BaseModel):
    request: str


class VideoIn(BaseModel):
    voice: str = "af_heart"


@app.get("/", response_class=HTMLResponse)
def index():
    return (STATIC / "index.html").read_text(encoding="utf-8")


@app.get("/api/health")
def health():
    import shutil
    return {"api_key": bool(ANTHROPIC_API_KEY), "model": CLAUDE_MODEL, "ffmpeg": bool(shutil.which("ffmpeg")),
            "npx": bool(shutil.which("npx") or shutil.which("npx.cmd")), "voices": VOICES}


@app.post("/api/validate")
def validate(body: UrlIn):
    try:
        return {"ok": True, "url": validate_url(body.url)}
    except NotSherpaArticle as e:
        raise HTTPException(400, str(e))


@app.post("/api/projects")
def create_project(body: UrlIn):
    try:
        art = fetch_article(body.url)
    except NotSherpaArticle as e:
        raise HTTPException(400, str(e))
    except RuntimeError as e:
        raise HTTPException(502, str(e))
    pid = store.project_id(art["url"])
    old = store.load(pid, "article.json")
    if old and old.get("text") != art["text"]:
        store.clear_after(pid, "summary")
        for f in ("summary.json",):
            p = store.pdir(pid) / f
            if p.exists(): p.unlink()
    store.save(pid, "article.json", art)
    return state(pid)


def _job_dict(pid, kind):
    j = jobs.latest(pid, kind)
    return j.as_dict() if j else None


@app.get("/api/projects/{pid}")
def state(pid: str):
    art = store.load(pid, "article.json")
    if not art:
        raise HTTPException(404, "Unknown project")
    sp = store.load(pid, "screenplay.json")
    sb = store.load(pid, "storyboard.json")
    files = {f: store.exists(pid, f) for f in ("screenplay.pdf", "storyboard.pdf", "video.mp4", "captions.srt")}
    return {"id": pid, "article": {k: art[k] for k in ("url", "title", "words")},
            "summary": store.load(pid, "summary.json"),
            "screenplay": sp, "storyboard": sb, "files": files,
            "jobs": {k: _job_dict(pid, k) for k in ("summary", "screenplay", "storyboard", "video")}}


def _need(pid, name, step):
    d = store.load(pid, name)
    if d is None:
        raise HTTPException(409, f"Do the {step} step first.")
    return d


@app.post("/api/projects/{pid}/summary")
def run_summary(pid: str):
    art = _need(pid, "article.json", "article")

    def work(job):
        job.update(0.1, "Reading the article and writing the summary…")
        s = summary.generate(art)
        store.clear_after(pid, "summary")
        store.save(pid, "summary.json", s)
    return jobs.start("summary", pid, work).as_dict()


@app.post("/api/projects/{pid}/screenplay")
def run_screenplay(pid: str):
    art, sm = _need(pid, "article.json", "article"), _need(pid, "summary.json", "summary")

    def work(job):
        job.update(0.1, "Writing the screenplay (about a minute)…")
        sp = screenplay.generate(art, sm)
        store.clear_after(pid, "screenplay")
        store.save(pid, "screenplay.json", sp)
        job.update(0.9, "Making the PDF…")
        pdf.screenplay_pdf(pid)
    return jobs.start("screenplay", pid, work).as_dict()


@app.post("/api/projects/{pid}/screenplay/edit")
def edit_screenplay(pid: str, body: EditIn):
    art, sp = _need(pid, "article.json", "article"), _need(pid, "screenplay.json", "screenplay")
    if len(body.request.strip()) < 5:
        raise HTTPException(400, "Describe the edit in a few words.")

    def work(job):
        job.update(0.1, "Applying your edits…")
        new = screenplay.edit(art, sp, body.request.strip())
        store.save(pid, "screenplay_prev.json", sp)
        store.clear_after(pid, "screenplay")
        store.save(pid, "screenplay.json", new)
        job.update(0.9, "Updating the PDF…")
        pdf.screenplay_pdf(pid)
    return jobs.start("screenplay", pid, work).as_dict()


@app.post("/api/projects/{pid}/storyboard")
def run_storyboard(pid: str):
    sp = _need(pid, "screenplay.json", "screenplay")

    def work(job):
        job.update(0.03, "Planning panels scene by scene…")
        sb = storyboard.generate(pid, sp, job)
        store.clear_after(pid, "storyboard")
        store.save(pid, "storyboard.json", sb)
        job.update(0.9, "Making the storyboard PDF…")
        pdf.storyboard_pdf(pid)
    return jobs.start("storyboard", pid, work).as_dict()


@app.post("/api/projects/{pid}/storyboard/edit")
def edit_storyboard(pid: str, body: EditIn):
    sp, sb = _need(pid, "screenplay.json", "screenplay"), _need(pid, "storyboard.json", "storyboard")
    if len(body.request.strip()) < 5:
        raise HTTPException(400, "Describe the edit in a few words.")

    def work(job):
        job.update(0.1, "Applying your edits to the storyboard…")
        new = storyboard.edit(pid, sp, sb, body.request.strip(), job)
        store.clear_after(pid, "storyboard")
        store.save(pid, "storyboard.json", new)
        job.update(0.9, "Updating the PDF…")
        pdf.storyboard_pdf(pid)
    return jobs.start("storyboard", pid, work).as_dict()


@app.post("/api/projects/{pid}/video")
def run_video(pid: str, body: VideoIn):
    _need(pid, "storyboard.json", "storyboard")
    voice = body.voice if body.voice in VOICES else "af_heart"
    return jobs.start("video", pid, video_render.run, pid, voice).as_dict()


@app.get("/api/jobs/{job_id}")
def job(job_id: str):
    j = jobs.get(job_id)
    if not j:
        raise HTTPException(404, "Unknown job")
    return j.as_dict()


ALLOWED = {"screenplay.pdf", "storyboard.pdf", "video.mp4", "captions.srt", "screenplay.json", "storyboard.json", "summary.json"}


@app.get("/api/projects/{pid}/files/{name}")
def file(pid: str, name: str, download: bool = False):
    if name not in ALLOWED:
        raise HTTPException(404, "Not found")
    p = store.pdir(pid) / name
    if not p.exists():
        raise HTTPException(404, "Not ready yet")
    title = (store.load(pid, "article.json") or {}).get("title", pid)
    nice = "".join(c for c in title if c.isalnum() or c in " -_").strip()[:80] or pid
    fname = f"{nice} - {name.split('.')[0]}.{name.split('.')[-1]}"
    return FileResponse(p, media_type=mimetypes.guess_type(name)[0] or "application/octet-stream",
                        filename=fname if download else None)


@app.get("/api/projects/{pid}/panels/{panel}.svg")
def panel(pid: str, panel: str):
    p = store.pdir(pid) / "panels" / f"{panel}.svg"
    if not p.exists() or "/" in panel or "\\" in panel:
        raise HTTPException(404, "Not found")
    return FileResponse(p, media_type="image/svg+xml")


def main():
    import uvicorn
    print(f"\n  Sherpa article-to-video app running at http://{HOST}:{PORT}\n")
    uvicorn.run(app, host=HOST, port=PORT, log_level="warning")


if __name__ == "__main__":
    main()
