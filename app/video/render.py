"""Step 4: the whole video pipeline, run as a background job."""
import json
import os
import re
import shutil
import subprocess
from .. import store
from . import tts, retime, compose, audio

HF_VERSION = "0.10.17"


def _exe(name):
    p = shutil.which(name) or shutil.which(name + ".cmd") or shutil.which(name + ".exe")
    if not p:
        raise RuntimeError(f"'{name}' isn't installed or isn't on PATH. See the README setup steps.")
    return p


def _srt(sb, path):
    words = [w for sc in sb["scenes"] for p in sc["panels"] for w in p["audio_sync"].get("words", [])]

    def ts(t):
        h, m, s = int(t // 3600), int(t % 3600 // 60), t % 60
        return f"{h:02d}:{m:02d}:{int(s):02d},{int(round((s - int(s)) * 1000)) % 1000:03d}"
    cues, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        text = " ".join(x["w"] for x in cur)
        nxt = words[i + 1] if i + 1 < len(words) else None
        if nxt is None or len(text) >= 38 or w["w"][-1] in ".?!:" or (w["w"][-1] == "," and len(text) > 22) or (nxt and nxt["at"] - w["end"] > 0.6):
            cues.append([cur[0]["at"], max(cur[-1]["end"] + 0.15, cur[0]["at"] + 0.9), text]); cur = []
    for k in range(len(cues) - 1):
        cues[k][1] = min(cues[k][1], cues[k + 1][0] - 0.02)
    path.write_text("\n".join(f"{i}\n{ts(a)} --> {ts(b)}\n{t}\n" for i, (a, b, t) in enumerate(cues, 1)), encoding="utf-8")


def run(job, pid, voice="af_heart"):
    sb = store.load(pid, "storyboard.json")
    if not sb:
        raise RuntimeError("Generate the storyboard first.")
    base = store.pdir(pid)
    hf = base / "video_project"
    a_dir = hf / "assets" / "audio"
    a_dir.mkdir(parents=True, exist_ok=True)

    job.update(0.02, "Recording the voiceover with Kokoro…")
    vo = tts.synth_scenes(sb, a_dir, voice=voice, job=job)
    store.save(pid, "vo_timing.json", vo)

    job.update(0.4, "Re-timing every cut to the spoken words…")
    timed = retime.retime(sb, vo)
    store.save(pid, "storyboard_timed.json", timed)

    job.update(0.45, "Synthesizing music and sound effects…")
    levels = audio.build(timed, a_dir, a_dir)

    job.update(0.5, "Building the animation…")
    compose.build(timed, hf, audio=True)

    job.update(0.52, "Rendering frames with HyperFrames (this takes several minutes)…")
    npx = _exe("npx")
    _exe("ffmpeg")
    renders = hf / "renders"
    renders.mkdir(exist_ok=True)
    proc = subprocess.Popen([npx, "--yes", f"hyperframes@{HF_VERSION}", "render", "--quality", "standard", "--fps", "24",
                             "-o", str(renders / "video.mp4")], cwd=str(hf), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding="utf-8", errors="replace")
    tail = []
    for line in proc.stdout:
        tail = (tail + [line.rstrip()])[-30:]
        m = re.search(r"(\d{1,3})%", line)
        if m:
            job.update(0.52 + 0.4 * min(100, int(m.group(1))) / 100, f"Rendering frames… {m.group(1)}%")
    if proc.wait() != 0 or not (renders / "video.mp4").exists():
        raise RuntimeError("HyperFrames render failed:\n" + "\n".join(tail[-12:]))

    job.update(0.94, "Mixing to -16 LUFS and adding captions…")
    srt = base / "captions.srt"
    _srt(timed, srt)
    ff = _exe("ffmpeg")
    meas = subprocess.run([ff, "-hide_banner", "-nostats", "-i", str(renders / "video.mp4"), "-vn",
                           "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                          capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    j = json.loads(meas[meas.rindex("{"):meas.rindex("}") + 1])
    ln = (f"loudnorm=I=-16:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:"
          f"measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    out = base / "video.mp4"
    r = subprocess.run([ff, "-v", "error", "-y", "-i", str(renders / "video.mp4"), "-i", str(srt), "-map", "0:v", "-map", "0:a", "-map", "1:0",
                        "-c:v", "copy", "-tag:v", "avc1", "-af", ln, "-ar", "48000", "-ac", "2", "-c:a", "aac", "-b:a", "192k",
                        "-c:s", "mov_text", "-metadata:s:s:0", "language=eng", "-movflags", "+faststart", str(out)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError("ffmpeg mix failed: " + r.stderr[-500:])
    store.save(pid, "video_manifest.json", {"meta": timed["meta"], "voice": voice, "levels": levels,
                                            "renderer": f"HyperFrames {HF_VERSION}, 1920x1080, 24 fps", "flags": timed.get("flags", [])})
    job.update(1.0, "Video ready")
