"""Re-time the storyboard to the recorded voiceover: same panels, order and cut words; new times."""
import copy

PAUSE, OUTRO_GAP, LEAD = 1.0, 0.6, 0.04


def retime(sb, vo):
    sb = copy.deepcopy(sb)
    scenes = sb["scenes"]
    t = 0.0
    for si, sc in enumerate(scenes):
        ps = sc["panels"]
        old0 = ps[0]["start_sec"]
        v = vo["scenes"].get(sc["scene_id"])
        start = t
        if v is None:
            nxt0 = scenes[si + 1]["panels"][0]["start_sec"] if si + 1 < len(scenes) else ps[-1]["end_sec"]
            old_len = max(1.0, nxt0 - old0)
            for p in ps:
                p["start_sec"] = round(start + (p["start_sec"] - old0), 2)
                p["audio_sync"]["words"] = []
            sc["vo"] = None
            vo_end = start + old_len
        else:
            words, idx = v["words"], 0
            for k, p in enumerate(ps):
                n = len(p["audio_sync"]["vo_excerpt"].split())
                p["start_sec"] = round(start if k == 0 else start + max(0.0, words[min(idx, len(words) - 1)]["start"] - LEAD), 2)
                p["audio_sync"]["words"] = [{"w": w["w"], "at": round(start + w["start"], 3), "end": round(start + w["end"], 3)} for w in words[idx:idx + n]]
                idx += n
            sc["vo"] = {"file": v["file"], "at_sec": round(start, 3), "dur_sec": v["dur"]}
            vo_end = start + v["dur"]
        sc["start_sec"] = round(start, 2)
        nxt = scenes[si + 1] if si + 1 < len(scenes) else None
        if nxt is None or v is None:
            t = vo_end
        elif not nxt["voiceover"].strip():
            t = vo_end + OUTRO_GAP
        else:
            t = vo_end + PAUSE
    allp = [p for sc in scenes for p in sc["panels"]]
    end = round(t, 2)
    for i, p in enumerate(allp):
        p["end_sec"] = allp[i + 1]["start_sec"] if i + 1 < len(allp) else end
        p["dur_sec"] = round(p["end_sec"] - p["start_sec"], 2)
    for sc in scenes:
        sc["end_sec"] = sc["panels"][-1]["end_sec"]
    sb["meta"]["duration_sec"] = end
    sb["meta"]["retimed_to_voiceover"] = {"voice": vo["voice"], "method": "Whisper word timestamps; cuts 0.04 s before their word; 1 s section pauses"}
    return sb
