"""Step 2: screenplay (and edits). Claude writes the content; the code computes all timings and checks fidelity."""
import re
from .llm import call_json, rulebook, FIDELITY
from .textcheck import quote_found, unknown_numbers
from .config import TARGET_WPM

SHOT = {"type": "object", "properties": {
    "id": {"type": "string", "description": "S<scene>.<n>, e.g. S2.1"},
    "syncs_to": {"type": "string", "description": "the single voiceover word this shot cuts on (empty for scenes without voiceover)"},
    "frame": {"type": "string"}, "action": {"type": "string"},
    "on_screen_text": {"type": "string"}, "camera": {"type": "string", "enum": ["static", "slow push", "slow pull out", "slow pan"]},
    "dur_sec": {"type": "number", "description": "only for scenes without voiceover"}},
    "required": ["id", "syncs_to", "frame", "action", "on_screen_text", "camera"]}
SCENE = {"type": "object", "properties": {
    "id": {"type": "string"},
    "section": {"type": "string", "enum": ["cold_open", "hook", "question", "explain", "apply", "close", "outro"]},
    "voiceover": {"type": "string"},
    "source": {"type": "object", "properties": {"type": {"type": "string", "enum": ["quote", "paraphrase", "connective"]},
                                                "evidence": {"type": "string"}}, "required": ["type", "evidence"]},
    "shots": {"type": "array", "items": SHOT},
    "bgm": {"type": "object", "properties": {"cue": {"type": "string", "enum": ["start", "continue", "dip", "swell", "change", "out"]},
                                             "mood": {"type": "string"}, "level": {"type": "string", "enum": ["bed", "up"]}},
            "required": ["cue", "mood", "level"]},
    "sfx": {"type": "array", "items": {"type": "object", "properties": {"shot": {"type": "string"}, "sound": {"type": "string"}},
                                       "required": ["shot", "sound"]}},
    "flags": {"type": "array", "items": {"type": "string"}}},
    "required": ["id", "section", "voiceover", "source", "shots", "bgm", "sfx", "flags"]}
SCHEMA = {"type": "object", "properties": {
    "title": {"type": "string"},
    "style": {"type": "object", "properties": {
        "visual_style": {"type": "string"},
        "palette": {"type": "object", "properties": {"base": {"type": "string"}, "ink": {"type": "string"},
                    "sections": {"type": "object", "description": "section name -> [light background hex, accent hex]",
                                 "additionalProperties": {"type": "array", "items": {"type": "string"}}}},
                    "required": ["base", "ink", "sections"]},
        "recurring_anchor": {"type": "object", "properties": {"id": {"type": "string"}, "description": {"type": "string"}}, "required": ["id", "description"]},
        "voice": {"type": "string"}, "music_bed": {"type": "string"}, "sfx_family": {"type": "string"}},
        "required": ["visual_style", "palette", "recurring_anchor", "voice", "music_bed", "sfx_family"]},
    "scenes": {"type": "array", "items": SCENE},
    "flags": {"type": "array", "items": {"type": "object", "properties": {"scene": {"type": "string"}, "issue": {"type": "string"}}, "required": ["scene", "issue"]}},
    "changelog": {"type": "array", "items": {"type": "string"}}},
    "required": ["title", "style", "scenes", "flags"]}


def system_prompt():
    return f"""You write screenplays for 3-4 minute animated explainer videos made from Pocket FM Sherpa Academy articles.
Follow this rulebook exactly:

<rulebook>
{rulebook('screenplay')}
</rulebook>

{FIDELITY}
Practical requirements for this app:
- Scene ids S1..Sn. S1 is a 7-second cold open (no voiceover, 1-2 shots with dur_sec). The last scene is a 12-second outro (no voiceover).
- Total voiceover 420-520 words. Each shot's syncs_to is one word that appears in that scene's voiceover, in order.
- palette.sections must have one entry per scene section name you use (e.g. "hook", "explain"), each [light background, accent].
- Visual notes describe simple flat 2D drawings that can be made from cards, dots, rings, simple characters, icons and short text.
- On-screen text only repeats words or numbers that are spoken."""


def generate(article: dict, summary: dict) -> dict:
    user = (f"Article: {article['title']}\nURL: {article['url']}\n\n<article>\n{article['text']}\n</article>\n\n"
            f"<approved_summary>\n{summary}\n</approved_summary>\n\nWrite the screenplay.")
    sp = call_json(system_prompt(), user, "submit_screenplay", SCHEMA, max_tokens=16000)
    return finalize(sp, article)


def edit(article: dict, current: dict, request: str) -> dict:
    clean = {k: v for k, v in current.items() if k not in ("meta",)}
    user = (f"<article>\n{article['text']}\n</article>\n\n<current_screenplay>\n{clean}\n</current_screenplay>\n\n"
            f"<edit_request>\n{request}\n</edit_request>\n\nApply the edit request and return the full revised screenplay. "
            "If an edit would add anything not in the article, don't apply it: add a flag explaining why. "
            "Fill changelog with one line per change.")
    sp = call_json(system_prompt(), user, "submit_screenplay", SCHEMA, max_tokens=16000)
    return finalize(sp, article)


def _clean(w):
    return re.sub(r"[^\w,']", "", w.lower().replace("’", "'"))


def finalize(sp: dict, article: dict) -> dict:
    """Compute timings at TARGET_WPM and run fidelity checks."""
    spw = 60 / TARGET_WPM
    t, total_words = 0.0, 0
    flags = [f for f in sp.get("flags", []) if isinstance(f, dict)]
    scenes = sp["scenes"]
    for si, sc in enumerate(scenes):
        words = sc["voiceover"].split()
        if words:
            if si > 0 and scenes[si - 1]["voiceover"].strip():
                t += 1.0                                  # section pause
            dur = len(words) * spw
            start = t
            pos = 0
            for k, sh in enumerate(sc["shots"]):
                if k == 0:
                    sh["start_sec"] = round(start, 1); continue
                key = _clean(sh.get("syncs_to", ""))
                idx = next((j for j in range(pos, len(words)) if key and _clean(words[j]).startswith(key)), None)
                if idx is None:
                    idx = min(len(words) - 1, pos + 1)
                    flags.append({"scene": sc["id"], "issue": f"{sh['id']}: sync word '{sh.get('syncs_to')}' isn't in the voiceover; placed by position."})
                sh["start_sec"] = round(start + idx * spw, 1); pos = idx + 1
            sc["start_sec"], sc["end_sec"] = round(start, 1), round(start + dur, 1)
            total_words += len(words)
        else:
            start = t + (0.6 if si == len(scenes) - 1 and si > 0 else 0)
            dflt = 7.0 if si == 0 else 12.0
            dsum = sum(sh.get("dur_sec") or 0 for sh in sc["shots"]) or dflt
            acc = start
            for sh in sc["shots"]:
                d = sh.get("dur_sec") or dsum / len(sc["shots"])
                sh["start_sec"] = round(acc, 1); acc += d
            sc["start_sec"], sc["end_sec"] = round(start, 1), round(start + dsum, 1)
        for k, sh in enumerate(sc["shots"]):
            nxt = sc["shots"][k + 1]["start_sec"] if k + 1 < len(sc["shots"]) else sc["end_sec"]
            sh["dur_sec"] = round(max(0.5, nxt - sh["start_sec"]), 1)
        for x in sc.get("sfx", []):
            sh = next((s for s in sc["shots"] if s["id"] == x["shot"]), sc["shots"][0])
            x["at_sec"] = sh["start_sec"]
        t = sc["end_sec"]
        # fidelity
        if sc["source"]["type"] != "connective" and sc["source"].get("evidence"):
            st = quote_found(sc["source"]["evidence"], article["text"])
            if st != "ok":
                flags.append({"scene": sc["id"], "issue": f"The evidence quote for this scene wasn't found word for word in the article ({st})."})
        bad = unknown_numbers(sc["voiceover"] + " " + " ".join(s.get("on_screen_text", "") for s in sc["shots"]), article["text"])
        if bad:
            flags.append({"scene": sc["id"], "issue": f"Number(s) {', '.join(sorted(bad))} aren't in the article. Check before using."})
        for f in sc.get("flags", []):
            flags.append({"scene": sc["id"], "issue": f})
    if not (380 <= total_words <= 560):
        flags.append({"scene": "all", "issue": f"Voiceover is {total_words} words; the rulebook aims for 420-520."})
    sp["flags"] = flags
    sp["meta"] = {"rulebook_version": "0.3", "article_url": article["url"], "article_title": article["title"],
                  "target_duration_sec": round(t, 1), "voiceover_word_count": total_words, "voiceover_wpm": TARGET_WPM, "fps": 24}
    return sp
