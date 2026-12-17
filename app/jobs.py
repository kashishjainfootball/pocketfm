"""Tiny background-job runner so long steps (storyboard, video) don't block the page."""
import threading
import traceback
import uuid
import time

_jobs = {}
_lock = threading.Lock()


class Job:
    def __init__(self, kind, pid):
        self.id = uuid.uuid4().hex[:12]
        self.kind, self.pid = kind, pid
        self.status = "running"          # running | done | error
        self.progress = 0.0
        self.message = "Starting…"
        self.error = None
        self.started = time.time()

    def update(self, progress=None, message=None):
        if progress is not None:
            self.progress = max(0.0, min(1.0, progress))
        if message:
            self.message = message

    def as_dict(self):
        return {"id": self.id, "kind": self.kind, "project": self.pid, "status": self.status,
                "progress": round(self.progress, 3), "message": self.message, "error": self.error,
                "elapsed": round(time.time() - self.started, 1)}


def start(kind, pid, fn, *args, **kwargs):
    """Run fn(job, *args) in a thread. Only one job of each kind per project at a time."""
    with _lock:
        for j in _jobs.values():
            if j.pid == pid and j.kind == kind and j.status == "running":
                return j
        job = Job(kind, pid)
        _jobs[job.id] = job

    def run():
        try:
            fn(job, *args, **kwargs)
            job.status, job.progress = "done", 1.0
            job.message = "Done"
        except Exception as e:  # surface the reason to the page
            job.status = "error"
            if isinstance(e, KeyError):
                job.error = f"Claude's answer was missing the field {e}. Try the step again."
            else:
                job.error = str(e) or e.__class__.__name__
            import traceback; traceback.print_exc()
            job.message = "Failed"
            traceback.print_exc()

    threading.Thread(target=run, daemon=True).start()
    return job


def get(job_id):
    return _jobs.get(job_id)


def latest(pid, kind):
    js = [j for j in _jobs.values() if j.pid == pid and j.kind == kind]
    return max(js, key=lambda j: j.started) if js else None
