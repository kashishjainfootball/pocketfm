"""Voiceover with Kokoro TTS, and word timings with faster-whisper."""
import re
import difflib
import urllib.request
import numpy as np
import soundfile as sf
from ..config import MODELS_DIR

KOKORO_FILES = {
    "kokoro-v1.0.onnx": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx",
    "voices-v1.0.bin": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin",
}
VOICES = ["af_heart", "am_michael", "bf_emma", "bm_george", "af_bella", "am_adam"]


def ensure_models(job=None):
    for name, url in KOKORO_FILES.items():
        p = MODELS_DIR / name
        if not p.exists() or p.stat().st_size < 1000:
            if job:
                job.update(message=f"Downloading voice model {name} (first run only)…")
            tmp = p.with_suffix(".part")
            urllib.request.urlretrieve(url, tmp)
            tmp.replace(p)


ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def num_words(n):
    n = int(n)
    if n < 20: return [ONES[n]]
    if n < 100: return [TENS[n // 10]] + ([ONES[n % 10]] if n % 10 else [])
    if n < 1000: return [ONES[n // 100], "hundred"] + (num_words(n % 100) if n % 100 else [])
    if n < 1_000_000: return num_words(n // 1000) + ["thousand"] + (num_words(n % 1000) if n % 1000 else [])
    if n < 1_000_000_000: return num_words(n // 1_000_000) + ["million"] + (num_words(n % 1_000_000) if n % 1_000_000 else [])
    return [str(n)]


def tokens(word):
    w = word.lower().replace("’", "'").replace("“", "").replace("”", "").replace('"', "")
    w = re.sub(r"[^\w',$.-]", "", w).strip(",.-")
    if re.fullmatch(r"\$?\d[\d,]*", w):
        return num_words(w.replace(",", "").replace("$", ""))
    return [p for p in re.split(r"[-.]", w) if p] or [w]


def _resample16(a, sr):
    n = int(len(a) * 16000 / sr)
    return np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype("float32")


def speakable(text):
    """Small pronunciation fixes for TTS (the script text itself is unchanged)."""
    return re.sub(r"\bFM\b", "F M", text)


def synth_scenes(storyboard, out_dir, voice="af_heart", job=None):
    from kokoro_onnx import Kokoro
    from faster_whisper import WhisperModel
    ensure_models(job)
    k = Kokoro(str(MODELS_DIR / "kokoro-v1.0.onnx"), str(MODELS_DIR / "voices-v1.0.bin"))
    if job:
        job.update(message="Loading Whisper (first run downloads ~150 MB)…")
    wm = WhisperModel("base.en", device="cpu", compute_type="int8", download_root=str(MODELS_DIR / "whisper"))
    lang = "en-gb" if voice.startswith("b") else "en-us"
    vo_scenes = [s for s in storyboard["scenes"] if s["voiceover"].strip()]
    result = {"voice": voice, "scenes": {}}
    for i, sc in enumerate(vo_scenes):
        if job:
            job.update(0.05 + 0.3 * i / len(vo_scenes), f"Recording voiceover {sc['scene_id']} ({i + 1}/{len(vo_scenes)})…")
        words = sc["voiceover"].split()
        speed = 0.82
        for _ in range(2):                         # aim for 135-150 wpm
            audio, sr = k.create(speakable(sc["voiceover"]), voice=voice, speed=speed, lang=lang)
            env = np.abs(audio) > 0.01
            i0 = max(0, int(np.argmax(env)) - int(0.03 * sr))
            i1 = len(audio) - max(0, int(np.argmax(env[::-1])) - int(0.12 * sr))
            audio = audio[i0:i1]
            wpm = len(words) / (len(audio) / sr) * 60
            if 132 <= wpm <= 152:
                break
            speed = max(0.6, min(1.1, speed * 142 / wpm))
        f = out_dir / f"vo_{sc['scene_id']}.wav"
        sf.write(f, audio, sr)
        segs, _ = wm.transcribe(_resample16(audio, sr), word_timestamps=True, language="en", initial_prompt=sc["voiceover"][:200])
        hw = [(w.word.strip(), w.start, w.end) for s in segs for w in s.words]
        a_tok, a_own, b_tok, b_own = [], [], [], []
        for wi, w in enumerate(words):
            for t in tokens(w): a_tok.append(t); a_own.append(wi)
        for hj, (w, _, _) in enumerate(hw):
            for t in tokens(w): b_tok.append(t); b_own.append(hj)
        sm = difflib.SequenceMatcher(a=a_tok, b=b_tok, autojunk=False)
        start, end = [None] * len(words), [None] * len(words)
        for blk in sm.get_matching_blocks():
            for q in range(blk.size):
                wi, hj = a_own[blk.a + q], b_own[blk.b + q]
                if start[wi] is None: start[wi] = hw[hj][1]
                end[wi] = hw[hj][2]
        known = [(i, s) for i, s in enumerate(start) if s is not None]
        dur = len(audio) / sr
        for i in range(len(words)):
            if start[i] is None:
                prev = max((p for p in known if p[0] < i), default=(-1, 0.0), key=lambda p: p[0])
                nxt = min((p for p in known if p[0] > i), default=(len(words), dur), key=lambda p: p[0])
                start[i] = prev[1] + (nxt[1] - prev[1]) * (i - prev[0]) / (nxt[0] - prev[0])
                end[i] = start[i] + 0.2
        result["scenes"][sc["scene_id"]] = {"file": f.name, "dur": round(dur, 3), "speed": round(speed, 3),
            "matched": f"{len(known)}/{len(words)}",
            "words": [{"w": w, "start": round(s, 3), "end": round(e, 3)} for w, s, e in zip(words, start, end)]}
    return result
