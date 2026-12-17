"""Step 3: storyboard (and edits), with the screenplay as the source of truth.

Claude plans each scene's panels (shot type, framing, transition, motion, drawing elements, animations).
The code times every panel from the screenplay, renders the drawings, and checks fidelity."""
import re
import json
from concurrent.futures import ThreadPoolExecutor
from .llm import call_json, rulebook, FIDELITY
from .panels import kit_doc, render_panel, drawn_text, KIT, ANIM_KINDS
from .textcheck import unknown_numbers, norm
from .config import TARGET_WPM
from . import store

PANEL = {"type": "object", "properties": {
    "panel_id": {"type": "string", "description": "the screenplay shot id, e.g. S4.3"},
    "shot_type": {"type": "string", "enum": ["EWS", "WS", "FS", "MS", "MCU", "CU", "ECU", "INS", "GFX", "TXT"]},
    "framing": {"type": "object", "properties": {"subject_placement": {"type": "string"}, "angle": {"type": "string"},
                "negative_space": {"type": "string"}, "screen_direction": {"type": "string"}},
                "required": ["subject_placement", "angle", "negative_space", "screen_direction"]},
    "camera": {"type": "string", "enum": ["static", "slow push", "slow pull out", "slow pan"]},
    "transition_in": {"type": "object", "properties": {"type": {"type": "string", "enum": ["CUT", "MATCH", "DISS", "WIPE", "ZOOM", "DRAW"]},
                      "dur_sec": {"type": "number"}}, "required": ["type", "dur_sec"]},
    "visual": {"type": "string"}, "motion": {"type": "string"}, "on_screen_text": {"type": "string"},
    "supports_vo": {"type": "string", "description": "the exact voiceover words this visual illustrates, copied from the voiceover; '(no voiceover)' for music-only scenes"},
    "elements": {"type": "array", "items": {"type": "object", "properties": {
        "id": {"type": "string"}, "fn": {"type": "string", "enum": list(KIT)}, "args": {"type": "object"}}, "required": ["id", "fn", "args"]}},
    "anims": {"type": "array", "items": {"type": "object", "properties": {
        "el": {"type": "string"}, "kind": {"type": "string", "enum": list(ANIM_KINDS)},
        "at": {"type": ["number", "string"], "description": "seconds after the cut (number) or 'w:<word>'"}, "opts": {"type": "object"}}, "required": ["el", "kind", "at"]}},
    "flags": {"type": "array", "items": {"type": "string"}}},
    "required": ["panel_id", "shot_type", "framing", "camera", "transition_in", "visual", "motion", "on_screen_text", "supports_vo", "elements", "anims", "flags"]}
SCHEMA = {"type": "object", "properties": {"panels": {"type": "array", "items": PANEL}, "changelog": {"type": "array", "items": {"type": "string"}}},
          "required": ["panels"]}


def system_prompt():
    return f"""You turn one scene of an approved screenplay into storyboard panels for an animated explainer video.
The screenplay is the source of truth: one panel per screenplay shot, same id and order. Preserve its meaning.
{FIDELITY} Every visual must support the voiceover words it plays under.

<storyboard_rulebook>
{rulebook('storyboard')}
</storyboard_rulebook>

Each panel is drawn with this drawing kit (flat 2D, the screenplay palette, one focal point, 20-40% empty space):
<drawing_kit>
{kit_doc()}
</drawing_kit>

Rules for elements and animations:
- The first element should usually set the scene (large shapes), then the subject. Keep 3-10 elements per panel.
- Use the recurring writer character and listener dots consistently: grey dot = not reached, lit dot = listening, dim dot = stopped.
- Only draw text or numbers that appear in the screenplay's voiceover or on-screen text.
- Animate what the visual note says moves. Time animations to spoken words with 'w:<word>' (a word that is spoken during this panel). Elements whose animation starts later are hidden until then.
- Transitions: CUT by default; WIPE (0.8 s) on the first panel of each new section after the hook; DISS for time passing; ZOOM into a detail. 20-30% of transitions soft.
- supports_vo must be copied exactly from the voiceover."""


def _phrase_snap(words, times, k, prev_start):
    """Move a cut back to the start of its phrase when that is at most 4 words earlier (storyboard rule 6.1)."""
    new = k
    for back in range(1, 5):
        q = k - back
        if q < 0:
            break
        if re.search(r"[.,:;?!]$", words[q]):
            if times[q + 1] - prev_start >= 1.7:
                new = q + 1
            break
    return new


def _scene_user(sp, sc, palette):
    shots = [{k: s[k] for k in ("id", "syncs_to", "frame", "action", "on_screen_text", "camera", "start_sec", "dur_sec")} for s in sc["shots"]]
    return json.dumps({"style": sp["style"], "scene": {"id": sc["id"], "section": sc["section"], "voiceover": sc["voiceover"],
                       "bgm": sc["bgm"], "sfx": sc.get("sfx", []), "shots": shots, "palette": palette}}, ensure_ascii=False)


def palette_for(sp, sc):
    secs = sp["style"]["palette"].get("sections", {})
    p = secs.get(sc["section"]) or secs.get(sc["id"])
    base = sp["style"]["palette"].get("base", "#F6F1E7")
    if not p or len(p) < 2:
        p = [base, sp["style"]["palette"].get("ink", "#2B2A33")]
    return p


def generate(pid, sp, job=None):
    scenes = sp["scenes"]
    results = {}

    def one(sc):
        out = call_json(system_prompt(), f"Storyboard this scene:\n{_scene_user(sp, sc, palette_for(sp, sc))}",
                        "submit_storyboard_scene", SCHEMA, max_tokens=16000)
        return sc["id"], out["panels"]

    done = 0
    with ThreadPoolExecutor(max_workers=3) as ex:
        for sid, panels in ex.map(one, scenes):
            results[sid] = panels
            done += 1
            if job:
                job.update(0.05 + 0.8 * done / len(scenes), f"Planned scene {sid} ({done}/{len(scenes)})")
    return finalize(pid, sp, results)


def edit(pid, sp, sb, request, job=None):
    cur = {p["panel_id"]: p for sc in sb["scenes"] for p in sc["panels"]}
    slim = [{**{k: v for k, v in p.items() if k in PANEL["properties"]}, "flags": p.get("model_flags", [])} for p in cur.values()]
    user = (f"<screenplay>\n{json.dumps({'style': sp['style'], 'scenes': [{k: s[k] for k in ('id', 'section', 'voiceover')} for s in sp['scenes']]}, ensure_ascii=False)}\n</screenplay>\n\n"
            f"<current_storyboard_panels>\n{json.dumps(slim, ensure_ascii=False)}\n</current_storyboard_panels>\n\n"
            f"<edit_request>\n{request}\n</edit_request>\n\nReturn only the panels that change, in full, plus a changelog. "
            "If an edit would add anything not in the screenplay or article, don't apply it: add a flag to that panel instead.")
    out = call_json(system_prompt(), user, "submit_storyboard_scene", SCHEMA, max_tokens=16000)
    for p in out["panels"]:
        if p["panel_id"] in cur:
            cur[p["panel_id"]] = p
    results = {}
    for sc in sp["scenes"]:
        results[sc["id"]] = [cur[s["id"]] for s in sc["shots"] if s["id"] in cur]
    sb2 = finalize(pid, sp, results)
    sb2["changelog"] = out.get("changelog", [])
    return sb2


def finalize(pid, sp, results):
    spw = 60 / TARGET_WPM
    pdir = store.pdir(pid) / "panels"
    pdir.mkdir(exist_ok=True)
    screen_text = " ".join(s["voiceover"] + " " + " ".join(x.get("on_screen_text", "") for x in s["shots"]) for s in sp["scenes"])
    scenes, flags = [], []
    for sc in sp["scenes"]:
        got = {p.get("panel_id"): p for p in results.get(sc["id"], [])}
        words = sc["voiceover"].split()
        wtimes = [sc["start_sec"] + i * spw for i in range(len(words))]
        pal = palette_for(sp, sc)
        panels = []
        starts = []
        for k, sh in enumerate(sc["shots"]):
            if words and k > 0:
                kidx = min(range(len(words)), key=lambda i: abs(wtimes[i] - sh["start_sec"]))
                kidx = _phrase_snap(words, wtimes, kidx, starts[-1])
                starts.append(round(wtimes[kidx], 2))
            else:
                starts.append(sh["start_sec"])
        for k, sh in enumerate(sc["shots"]):
            p = got.get(sh["id"])
            if p is None:
                flags.append({"panel": sh["id"], "issue": "Claude didn't return this panel; a plain placeholder was drawn."})
                p = {"panel_id": sh["id"], "shot_type": "WS", "framing": {"subject_placement": "center", "angle": "eye level", "negative_space": "", "screen_direction": ""},
                     "camera": sh["camera"], "transition_in": {"type": "CUT", "dur_sec": 0}, "visual": sh["frame"], "motion": sh["action"],
                     "on_screen_text": sh.get("on_screen_text", ""), "supports_vo": "", "elements": [], "anims": [], "flags": []}
            a = starts[k]
            b = starts[k + 1] if k + 1 < len(starts) else sc["end_sec"]
            exc = [(w, t) for w, t in zip(words, wtimes) if a - 0.06 <= t < b - 0.06]
            svg, problems = render_panel(p, pal[0])
            (pdir / f"{sh['id']}.svg").write_text(svg, encoding="utf-8")
            model_flags = list(p.get("model_flags", p.get("flags", [])))
            p["model_flags"] = model_flags
            pf = model_flags + problems
            sup = p.get("supports_vo", "")
            if words and (not sup or norm(sup) not in norm(sc["voiceover"])):
                pf.append("supports_vo isn't copied from the voiceover; check that this visual matches what is said.")
            bad = unknown_numbers(" ".join(drawn_text(svg)), screen_text)
            if bad:
                pf.append(f"Number(s) drawn on screen that aren't in the screenplay: {', '.join(sorted(bad))}.")
            ids = {e.get("id") for e in p.get("elements", [])}
            ids |= {f"{e.get('id')}-{s}" for e in p.get("elements", []) if e.get("fn") == "dot_grid" for s in ("base", "solid", "band")}
            ex_words = [re.sub(r"[^\w,']", "", w.lower()) for w, _ in exc]
            for an in p.get("anims", []):
                if an.get("el") not in ids:
                    pf.append(f"Animation targets '{an.get('el')}', which isn't drawn; it will be skipped.")
                at = an.get("at")
                if isinstance(at, str) and at.startswith("w:"):
                    key = re.sub(r"[^\w,']", "", at[2:].split("#")[0].lower())
                    if not any(w.startswith(key) for w in ex_words):
                        pf.append(f"Animation cue '{at}' isn't spoken during this panel; it will play at the cut instead.")
            panels.append({**p, "panel_id": sh["id"], "start_sec": round(a, 2), "end_sec": round(b, 2), "dur_sec": round(b - a, 2),
                           "palette": pal, "image": f"panels/{sh['id']}.svg",
                           "audio_sync": {"vo_excerpt": " ".join(w for w, _ in exc), "sync_word": sh.get("syncs_to", ""),
                                          "cut_on_word": exc[0][0].strip('.,:;?!"“”') if exc else "(no voiceover)",
                                          "words": [{"w": w, "at": round(t, 3), "end": round(t + spw * 0.9, 3)} for w, t in exc],
                                          "sfx": [x for x in sc.get("sfx", []) if x["shot"] == sh["id"]], "bgm": sc["bgm"] if k == 0 else "continue"},
                           "flags": pf})
            for f in pf:
                flags.append({"panel": sh["id"], "issue": f})
        # last panel of a scene runs through the section pause
        scenes.append({"scene_id": sc["id"], "section": sc["section"], "start_sec": sc["start_sec"], "end_sec": sc["end_sec"],
                       "voiceover": sc["voiceover"], "bgm": sc["bgm"], "palette": pal, "panels": panels})
    allp = [p for s in scenes for p in s["panels"]]
    for i, p in enumerate(allp[:-1]):
        nxt = allp[i + 1]["start_sec"]
        p["end_sec"] = nxt
        p["dur_sec"] = round(nxt - p["start_sec"], 2)
    for s in scenes:
        s["end_sec"] = s["panels"][-1]["end_sec"]
    tt = {}
    for p in allp:
        tt[p["transition_in"]["type"]] = tt.get(p["transition_in"]["type"], 0) + 1
    return {"meta": {"storyboard_rulebook_version": "0.2", "source_of_truth": "screenplay.json", **{k: sp["meta"][k] for k in ("article_url", "article_title")},
                     "duration_sec": allp[-1]["end_sec"], "fps": 24, "resolution": [1920, 1080], "panel_count": len(allp), "transition_counts": tt},
            "style": sp["style"], "scenes": scenes,
            "flags": flags + [{"panel": f["scene"], "issue": f["issue"], "source": "screenplay"} for f in sp.get("flags", [])]}
