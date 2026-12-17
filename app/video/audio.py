"""Voiceover stem + synthesized music bed + synthesized sound effects, placed from the re-timed storyboard.
Music sits about 19.5 dB under the voice (screenplay rulebook v0.3), up in the cold open and outro, with dips at section changes."""
import math
import re
from pathlib import Path
import numpy as np
import soundfile as sf
from ..config import MUSIC_DB_UNDER_VOICE
from .compose import resolve

SR = 48000
rng = np.random.default_rng(7)


def t2i(t): return int(round(t * SR))


def _resample(a, sr):
    n = int(len(a) * SR / sr)
    return np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a)


def place(buf, sig, t, gain=1.0):
    i = t2i(t); j = min(len(buf), i + len(sig))
    if 0 <= i < len(buf) and j > i:
        buf[i:j] += sig[: j - i] * gain


def env(n, a=0.005):
    e = np.ones(n); na = max(1, int(a * SR)); e[:na] = np.linspace(0, 1, na); return e


def lp(x, a):
    y = np.empty_like(x); acc = 0.0
    for i, v in enumerate(x):
        acc += a * (v - acc); y[i] = acc
    return y


def mtof(m): return 440 * 2 ** ((m - 69) / 12)


def rms_db(x): return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12)


# ---------- instruments ----------
def marimba(f, dur=0.9, amp=1.0):
    n = int(dur * SR); t = np.arange(n) / SR
    s = (np.sin(2 * np.pi * f * t) * np.exp(-t / 0.45) + 0.35 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t / 0.08)
         + 0.12 * np.sin(2 * np.pi * f * 9.2 * t) * np.exp(-t / 0.03))
    return s * env(n, 0.003) * amp


def pluck(f, dur=1.0, amp=1.0):
    n = int(dur * SR); p = max(2, int(SR / f)); buf = rng.uniform(-1, 1, p); out = np.empty(n)
    for i in range(n):
        out[i] = buf[i % p]; buf[i % p] = 0.4985 * (buf[i % p] + buf[(i + 1) % p])
    return out * env(n, 0.002) * amp


def bass(f, dur=1.2, amp=1.0):
    n = int(dur * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) + 0.2 * np.sin(4 * np.pi * f * t)) * np.exp(-t / 0.6) * env(n, 0.01) * amp


def pad(freqs, dur, amp=1.0):
    n = int(dur * SR); t = np.arange(n) / SR; s = np.zeros(n)
    for f in freqs:
        for det in (-0.6, 0.6):
            s += np.sin(2 * np.pi * (f + det) * t)
    e = np.minimum(1, t / 1.2) * np.clip(np.minimum(1, (dur - t) / 1.2), 0, 1)
    return s * e * amp / (2 * len(freqs))


def shaker(amp=1.0):
    n = int(0.06 * SR); x = rng.normal(0, 1, n); x = x - lp(x, 0.3)
    return x * np.exp(-np.arange(n) / (0.012 * SR)) * amp


CH = {"C": [60, 64, 67], "Am": [57, 60, 64], "F": [53, 57, 60], "G": [55, 59, 62], "Dm": [50, 53, 57], "E": [52, 56, 59]}
BPM = 96; BEAT = 60 / BPM; BAR = 4 * BEAT
PROGS = {"theme": ["C", "Am", "F", "G"], "loop": ["C", "G", "Am", "F"], "warm": ["F", "C", "G", "Am"],
         "tension": ["Am", "F", "Dm", "E"], "lift": ["F", "G", "C", "Am"]}


def style_for(sc, idx):
    """(progression, notes per bar, bass, pulse, pad, pluck) from the scene's section and music cue."""
    sec, mood, cue = sc["section"], (sc["bgm"].get("mood") or "").lower(), sc["bgm"].get("cue")
    if any(w in mood for w in ("tension", "tense", "minor", "uneasy")):
        return ("tension", 4, True, False, True, False)
    if sec == "cold_open": return ("theme", 8, False, False, True, True)
    if sec == "hook" or cue == "dip": return ("theme", 4, False, False, False, True)
    if sec == "question": return ("theme", 4, True, False, False, True)
    if sec == "apply": return ("lift", 8, True, True, False, True)
    if sec in ("close", "outro"): return ("theme", 8, True, False, True, True)
    return (["loop", "warm"][idx % 2], 8, True, idx % 2 == 0, idx % 2 == 1, False)


def music_track(sb, n_samples, end):
    music = np.zeros(n_samples)
    scenes = sb["scenes"]
    styles = {sc["scene_id"]: style_for(sc, i) for i, sc in enumerate(scenes)}

    def scene_at(t):
        cur = scenes[0]
        for sc in scenes:
            if sc["start_sec"] <= t: cur = sc
        return cur

    for b in range(int(end / BAR) + 1):
        t0 = b * BAR
        if t0 > end - 1.0: break
        prog, dens, has_bass, pulse, has_pad, has_pluck = styles[scene_at(t0 + 0.01)["scene_id"]]
        ch = CH[PROGS[prog][b % 4]]
        last = t0 + BAR > end - 3.5
        if last: ch = CH["C"]
        tones = [ch[0] + 12, ch[1] + 12, ch[2] + 12, ch[1] + 24]
        pat = [0, 2, 1, 3, 2, 1, 3, 2] if dens == 8 else [0, 1, 2, 3]
        step = BAR / len(pat)
        for i, k in enumerate(pat):
            if last and i > 0: break
            place(music, marimba(mtof(tones[k]), 1.0, 0.55 if i % 2 == 0 else 0.4), t0 + i * step)
        if has_bass: place(music, bass(mtof(ch[0] - 24), BAR * 0.95, 0.7), t0)
        if has_pluck and not last:
            place(music, pluck(mtof(ch[2]), 1.0, 0.25), t0 + BEAT * 1.5); place(music, pluck(mtof(ch[0] + 12), 1.0, 0.2), t0 + BEAT * 3.5)
        if pulse and not last:
            for i in range(8): place(music, shaker(0.18 if i % 2 else 0.1), t0 + i * BEAT / 2)
        if has_pad: place(music, pad([mtof(x) for x in ch], BAR + 1.0, 0.35), t0)
        if last:
            place(music, pad([mtof(x) for x in CH["C"]] + [mtof(48)], 4.0, 0.5), t0); place(music, bass(mtof(36), 3.5, 0.8), t0)
    return music


# ---------- sound effects ----------
def noise(n): return rng.normal(0, 1, n)
def bp(x, lo, hi): return lp(x, min(0.99, 2 * math.pi * hi / SR)) - lp(x, min(0.99, 2 * math.pi * lo / SR))


def s_click(f=2500, amp=1.0):
    n = int(0.025 * SR); t = np.arange(n) / SR
    return (0.6 * np.sin(2 * np.pi * f * t) + 0.4 * bp(noise(n), 1500, 6000)) * np.exp(-t / 0.006) * amp


def s_thump():
    n = int(0.3 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * (90 - 40 * t) * t) * np.exp(-t / 0.08) + 0.2 * bp(noise(n), 100, 900) * np.exp(-t / 0.02)


def s_whoosh(dur=0.7):
    n = int(dur * SR); t = np.arange(n) / SR; x = noise(n); out = np.zeros(n); seg = int(0.05 * SR)
    for i in range(0, n, seg):
        fr = 300 + 2200 * (i / n); out[i:i + seg] = bp(x[i:i + seg], fr * 0.6, fr * 1.6)
    return out * np.sin(np.pi * t / dur) ** 2 * 0.9


def s_cluster(count=8, spread=0.8, base=84):
    out = np.zeros(int((spread + 0.7) * SR)); notes = [0, 2, 4, 7, 9, 12, 14, 16]
    for i in range(count): place(out, pluck(mtof(base + notes[i % len(notes)]), 0.6, 0.6), spread * i / max(1, count - 1), 0.5)
    return out


def s_rising():
    out = np.zeros(int(0.7 * SR)); place(out, pluck(mtof(76), 0.6, 0.6), 0); place(out, pluck(mtof(83), 0.5, 0.6), 0.12); return out


def s_hum(dur=1.5):
    n = int(dur * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 140 * t) + 0.4 * np.sin(2 * np.pi * 280 * t)) * (0.6 + 0.4 * np.sin(2 * np.pi * 6 * t)) * np.minimum(1, t / 0.3) * np.clip(np.minimum(1, (dur - t) / 0.3), 0, 1) * 0.25


def s_boink():
    n = int(0.25 * SR); t = np.arange(n) / SR; f = 620 * np.exp(-t * 6)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.07) * 0.7


def s_flip():
    out = np.zeros(int(0.15 * SR)); n = int(0.04 * SR)
    for k, off in enumerate((0.0, 0.06)): place(out, bp(noise(n), 900, 4000) * np.hanning(n) * (0.7 - 0.25 * k), off)
    return out


def s_tagdrop():
    n = int(0.12 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * 900 * t) * np.exp(-t / 0.025) * 0.6


def s_oops():
    out = np.zeros(int(0.9 * SR)); place(out, pluck(mtof(55), 0.6, 0.6), 0); place(out, pluck(mtof(53), 0.7, 0.6), 0.18); return out


def s_desc():
    n = int(0.7 * SR); t = np.arange(n) / SR; f = 700 * (0.5 ** (t / 0.7))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.35) * 0.5


def s_hollow():
    n = int(1.2 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 220 * t) + 0.5 * np.sin(2 * np.pi * 330 * t)) * np.exp(-t / 0.4) * env(n, 0.02) * 0.4


def s_slide():
    n = int(0.3 * SR); t = np.arange(n) / SR
    return bp(noise(n), 400, 1800) * np.sin(np.pi * t / 0.3) * 0.35


def s_squeeze():
    n = int(0.18 * SR); t = np.arange(n) / SR; f = 300 + 300 * t / 0.18
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / 0.18) * 0.4


def s_denied():
    out = np.zeros(int(0.2 * SR)); place(out, s_click(420, 0.8), 0); place(out, s_click(380, 0.7), 0.08); return out


def s_chime():
    n = int(1.8 * SR); t = np.arange(n) / SR; f = 1046.5
    return (np.sin(2 * np.pi * f * t) * np.exp(-t / 0.6) + 0.4 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t / 0.25)
            + 0.2 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t / 0.1)) * env(n, 0.002) * 0.45


def s_puzzle():
    out = np.zeros(int(0.35 * SR)); place(out, s_click(1800, 0.7), 0); place(out, s_click(1400, 0.6), 0.045); place(out, s_thump() * 0.5, 0.05); return out


# keyword -> synth (first match wins)
SFX_MAP = [
    (r"cluster|cascade|sparkle|twinkle|many plucks", lambda: s_cluster(10, 0.9)), (r"rising|rise|up-?pluck", s_rising),
    (r"whoosh|ripple|swoosh|wipe", s_whoosh), (r"thump|land|drop(?!s)|impact", s_thump), (r"hum|scanner|buzz", s_hum),
    (r"boink|bounce|boing", s_boink), (r"flip|page|card turn", s_flip), (r"tag|tap|wood", s_tagdrop),
    (r"oops|wrong|mistake", s_oops), (r"descend|falling|down tone|sad", s_desc), (r"hollow|gap|empty", s_hollow),
    (r"slide|swipe", s_slide), (r"squeeze|squish", s_squeeze), (r"denied|error|no-?go", s_denied),
    (r"chime|bell|ding|success", s_chime), (r"puzzle|lock|snap", s_puzzle), (r"pencil|tick|check", lambda: s_click(3200, 0.6)),
    (r"pluck", lambda: pluck(mtof(79), 0.6, 0.6)), (r"click|pop", s_click),
]


def sfx_for(desc):
    d = (desc or "").lower()
    for pat, fn in SFX_MAP:
        if re.search(pat, d):
            return fn()
    return s_click(2200, 0.6)


def build(sb, vo_dir: Path, out_dir: Path):
    end = sb["meta"]["duration_sec"]
    N = t2i(end) + SR
    vo = np.zeros(N)
    for sc in sb["scenes"]:
        if sc.get("vo"):
            a, sr = sf.read(str(vo_dir / sc["vo"]["file"]), dtype="float64")
            place(vo, _resample(a, sr), sc["vo"]["at_sec"])
    voiced = np.abs(vo) > 0.003
    vo_db = rms_db(vo[voiced]) if voiced.any() else -20.0

    music = music_track(sb, N, end)
    nz = music[: t2i(end)]
    mus_db = rms_db(nz[np.abs(nz) > 1e-4])
    base_gain = 10 ** (((vo_db - MUSIC_DB_UNDER_VOICE) - mus_db) / 20)
    tt = np.arange(N) / SR
    up = np.zeros(N)
    vo_scenes = [s for s in sb["scenes"] if s.get("vo")]
    if vo_scenes:
        first_vo, last_vo_end = vo_scenes[0]["start_sec"], vo_scenes[-1]["vo"]["at_sec"] + vo_scenes[-1]["vo"]["dur_sec"]
        up += np.clip((first_vo - tt) / 0.8, 0, 1) * 9.0
        up += np.clip((tt - last_vo_end - 0.3) / 1.2, 0, 1) * 9.0
        for sc in vo_scenes[1:]:
            up -= 6.0 * np.exp(-((tt - (sc["start_sec"] - 0.5)) / 0.55) ** 2)
    act = np.convolve(voiced.astype(float), np.ones(int(0.3 * SR)) / int(0.3 * SR), mode="same")
    up -= 2.0 * act
    music *= base_gain * 10 ** (up / 20)
    fade = t2i(2.5); e = t2i(end)
    music[max(0, e - fade):e] *= np.linspace(1, 0, min(fade, e))
    music[e:] = 0

    sfx = np.zeros(N)
    for sc in sb["scenes"]:
        for p in sc["panels"]:
            sounds = p["audio_sync"].get("sfx", [])
            if not sounds:
                continue
            times = sorted(min(max(resolve(a.get("at", 0), p), p["start_sec"]), p["end_sec"] - 0.1) for a in p.get("anims", [])) or [p["start_sec"]]
            for i, x in enumerate(sounds):
                desc = x.get("sound", "")
                m = re.search(r"\b(two|three|four|2|3|4)\b", desc.lower())
                count = {"two": 2, "three": 3, "four": 4}.get(m.group(1), int(m.group(1)) if m and m.group(1).isdigit() else 1) if m else 1
                for t in (times[i:i + count] if count > 1 else [times[min(i, len(times) - 1)]]):
                    place(sfx, sfx_for(desc), t, 0.8)
    if np.abs(sfx).max() > 0:
        s_db = rms_db(sfx[np.abs(sfx) > 1e-3])
        sfx *= 10 ** (((vo_db - 9) - s_db) / 20)

    out_dir.mkdir(parents=True, exist_ok=True)
    for name, x in (("vo", vo), ("music", music), ("sfx", sfx)):
        sf.write(str(out_dir / f"{name}.wav"), (x[: t2i(end)] * 0.7).astype(np.float32), SR, subtype="PCM_16")
    return {"vo_db": round(float(vo_db), 1), "music_under_voice_db": MUSIC_DB_UNDER_VOICE}
