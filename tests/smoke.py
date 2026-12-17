"""End-to-end smoke test with Claude's responses stubbed (no API key needed).

Runs every step through the real web API: article fetch (from a saved page), summary, screenplay, screenplay edit,
storyboard, storyboard edit, PDFs, and the full video render (Kokoro, Whisper, HyperFrames, ffmpeg).

    python -m tests.smoke            # everything
    python -m tests.smoke --no-video # skip the video render
"""
import json
import sys
import time
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import os
os.environ.setdefault("ANTHROPIC_API_KEY", "test-key")
os.environ["PROJECTS_DIR"] = str(ROOT / "tests" / "_out")

from fastapi.testclient import TestClient  # noqa: E402
from app import server  # noqa: E402

URL = "https://sherpa.pocketfm.com/academy/grow-your-audience/how-listeners-find-your-story"
HTML = (ROOT / "tests" / "fixtures" / "article.html").read_text(encoding="utf-8")

SUMMARY = {"title": "How does Pocket FM decide who hears my story?",
           "core_idea": "Your series goes to a small group first, and that group's listening decides who hears it next.",
           "key_points": [{"point": "The system waits for 30 to 40 listeners, then widens the circle.", "evidence": "It waits for at least 30 to 40 people to start listening."},
                          {"point": "Early episodes decide how fast the circle widens.", "evidence": "somewhere between about 45 and 80 of every 100 Episode 1 listeners press play on Episode 2"}],
           "examples": [{"example": "Publishing Episode 1 tonight: a few dozen strangers decide.", "evidence": "By tomorrow, a few dozen people have pressed play on it."}],
           "flags": []}

PAL = {"base": "#F6F1E7", "ink": "#2B2A33", "sections": {"cold_open": ["#F6F1E7", "#2B2A33"], "hook": ["#FAECE7", "#E8684A"], "outro": ["#F6F1E7", "#2B2A33"]}}
SCREENPLAY = {"title": SUMMARY["title"],
    "style": {"visual_style": "flat 2D", "palette": PAL, "recurring_anchor": {"id": "writer", "description": "round-headed writer"},
              "voice": "calm, warm", "music_bed": "light marimba", "sfx_family": "soft plucks"},
    "scenes": [
        {"id": "S1", "section": "cold_open", "voiceover": "", "source": {"type": "connective", "evidence": ""},
         "shots": [{"id": "S1.1", "syncs_to": "", "frame": "Quote card.", "action": "Types on.", "on_screen_text": "Each circle of listeners earns you the next one.", "camera": "static", "dur_sec": 4},
                   {"id": "S1.2", "syncs_to": "", "frame": "Title card.", "action": "Rings ripple.", "on_screen_text": "How does Pocket FM decide who hears my story?", "camera": "slow push", "dur_sec": 3}],
         "bgm": {"cue": "start", "mood": "curious", "level": "up"}, "sfx": [{"shot": "S1.2", "sound": "ripple whoosh"}], "flags": []},
        {"id": "S2", "section": "hook", "voiceover": "Say you publish Episode 1 tonight. By tomorrow, a few dozen people have pressed play. You'll never meet them. But between them, they're about to decide whether anyone else gets to hear it.",
         "source": {"type": "paraphrase", "evidence": "Say you publish Episode 1 tonight. By tomorrow, a few dozen people have pressed play on it."},
         "shots": [{"id": "S2.1", "syncs_to": "publish", "frame": "Night. The writer taps publish.", "action": "An Episode 1 card floats up.", "on_screen_text": "", "camera": "static"},
                   {"id": "S2.2", "syncs_to": "tomorrow", "frame": "Morning. Dots light up.", "action": "Dots pop in.", "on_screen_text": "", "camera": "slow pan"},
                   {"id": "S2.3", "syncs_to": "decide", "frame": "Dots gather by a door.", "action": "They gather.", "on_screen_text": "", "camera": "slow push"}],
         "bgm": {"cue": "dip", "mood": "sparse", "level": "bed"}, "sfx": [{"shot": "S2.1", "sound": "soft click"}, {"shot": "S2.2", "sound": "cluster of tiny plucks"}], "flags": []},
        {"id": "S3", "section": "outro", "voiceover": "", "source": {"type": "connective", "evidence": ""},
         "shots": [{"id": "S3.1", "syncs_to": "", "frame": "End card.", "action": "Rings ripple.", "on_screen_text": "sherpa.pocketfm.com/academy", "camera": "static", "dur_sec": 6}],
         "bgm": {"cue": "swell", "mood": "resolve", "level": "up"}, "sfx": [], "flags": []}],
    "flags": [{"scene": "S2", "issue": "Shortened for the smoke test."}]}


def panel(pid, elements, anims, sup, shot="WS", tin="CUT", cam="static"):
    return {"panel_id": pid, "shot_type": shot, "framing": {"subject_placement": "center", "angle": "eye level", "negative_space": "sides", "screen_direction": "left to right"},
            "camera": cam, "transition_in": {"type": tin, "dur_sec": 0.6 if tin != "CUT" else 0}, "visual": f"Panel {pid}", "motion": "Moves.",
            "on_screen_text": "", "supports_vo": sup, "elements": elements, "anims": anims, "flags": []}


PANELS = {
    "S1": [panel("S1.1", [{"id": "q", "fn": "text", "args": {"x": 960, "y": 540, "s": "“Each circle of listeners earns you the next one.”", "size": 64}}],
                 [{"el": "q", "kind": "blur", "at": 0.4}], "(no voiceover)", "TXT", "DISS"),
           panel("S1.2", [{"id": "rings", "fn": "rings", "args": {"cx": 960, "cy": 540, "radii": [120, 240, 380]}},
                          {"id": "t", "fn": "text", "args": {"x": 960, "y": 900, "s": "How does Pocket FM decide who hears my story?", "size": 52}}],
                 [{"el": "rings", "kind": "ripple", "at": 0.1, "opts": {"each": 0.2}}, {"el": "t", "kind": "blur", "at": 0.5}], "(no voiceover)", "GFX", "DISS")],
    "S2": [panel("S2.1", [{"id": "w", "fn": "writer", "args": {"x": 1400, "y": 1000, "s": 1.2, "arms": "type", "look": "left"}},
                          {"id": "card", "fn": "card", "args": {"x": 900, "y": 330, "w": 300, "h": 170, "label": "Episode 1"}}],
                 [{"el": "w", "kind": "bob", "at": "w:publish"}, {"el": "card", "kind": "rise", "at": "w:publish", "opts": {"dy": 160}}],
                 "Say you publish Episode 1 tonight.", "FS", "DISS"),
           panel("S2.2", [{"id": "sky", "fn": "skyline", "args": {"y": 1080}},
                          {"id": "dots", "fn": "scatter", "args": {"n": 30, "box": [120, 120, 1800, 640], "state": "lit", "color": "#E8684A", "r": 20, "seed": 3}},
                          {"id": "grid", "fn": "dot_grid", "args": {"x": 1300, "y": 700, "solid": 4, "band": 3, "color": "#E8684A"}},
                          {"id": "bad", "fn": "not_a_drawing", "args": {}}],
                 [{"el": "dots", "kind": "popst", "at": 0.2, "opts": {"spread": 2.0}}, {"el": "grid-solid", "kind": "popst", "at": "w:play"}],
                 "By tomorrow, a few dozen people have pressed play.", "EWS", "DISS", "slow pan"),
           panel("S2.3", [{"id": "dots", "fn": "scatter", "args": {"n": 20, "box": [180, 380, 720, 820], "state": "lit", "color": "#E8684A", "r": 22, "seed": 7}},
                          {"id": "door", "fn": "door", "args": {"x": 1300, "y": 330, "w": 240, "h": 420}},
                          {"id": "n", "fn": "text", "args": {"x": 960, "y": 960, "s": "999 listeners", "size": 48}}],
                 [{"el": "dots", "kind": "gather", "at": 0, "opts": {"spread": 500}}, {"el": "door", "kind": "pulse", "at": "w:anyone"}],
                 "they're about to decide whether anyone else gets to hear it.", "WS", "CUT", "slow push")],
    "S3": [panel("S3.1", [{"id": "rings", "fn": "rings", "args": {"cx": 960, "cy": 540, "radii": [200, 360, 520], "opacity": 0.15}},
                          {"id": "u", "fn": "text", "args": {"x": 960, "y": 560, "s": "sherpa.pocketfm.com/academy", "size": 48}}],
                 [{"el": "rings", "kind": "ripple", "at": 0}, {"el": "u", "kind": "fade", "at": 0.8}], "(no voiceover)", "TXT", "DISS")],
}


def fake_call_json(system, user, tool_name, schema, max_tokens=16000, retries=2):
    if tool_name == "submit_summary":
        return json.loads(json.dumps(SUMMARY))
    if tool_name == "submit_screenplay":
        sp = json.loads(json.dumps(SCREENPLAY))
        if "<edit_request>" in user:
            sp["scenes"][1]["voiceover"] = sp["scenes"][1]["voiceover"].replace("You'll never meet them.", "You will never meet them.")
            sp["changelog"] = ["S2: spelled out 'You will'."]
        return sp
    if tool_name == "submit_storyboard_scene":
        if "<edit_request>" in user:
            p = json.loads(json.dumps(PANELS["S2"][0])); p["camera"] = "slow push"
            return {"panels": [p], "changelog": ["S2.1: slow push."]}
        sid = json.loads(user.split("\n", 1)[1])["scene"]["id"]
        return {"panels": json.loads(json.dumps(PANELS[sid]))}
    raise AssertionError(tool_name)


class R:
    status_code = 200
    text = HTML


def wait(c, job, timeout=1800):
    t0 = time.time()
    while job["status"] == "running":
        time.sleep(1)
        job = c.get(f"/api/jobs/{job['id']}").json()
        if time.time() - t0 > timeout:
            raise TimeoutError(job)
    print(f"   {job['kind']}: {job['status']} in {job['elapsed']}s {job.get('error') or ''}")
    assert job["status"] == "done", job
    return job


def main():
    video = "--no-video" not in sys.argv
    with mock.patch("app.llm.call_json", fake_call_json), mock.patch("app.summary.call_json", fake_call_json), \
         mock.patch("app.screenplay.call_json", fake_call_json), mock.patch("app.storyboard.call_json", fake_call_json), \
         mock.patch("app.article.requests.get", return_value=R()):
        c = TestClient(server.app)
        print("health", c.get("/api/health").json())
        bad = c.post("/api/projects", json={"url": "https://example.com/academy/a/b"})
        assert bad.status_code == 400, bad.text
        print("   bad URL rejected:", bad.json()["detail"])
        st = c.post("/api/projects", json={"url": URL}).json()
        pid = st["id"]
        print("project", pid, st["article"])
        wait(c, c.post(f"/api/projects/{pid}/summary").json())
        s = c.get(f"/api/projects/{pid}").json()["summary"]
        print("   summary checks:", [k["evidence_check"] for k in s["key_points"]], "flags:", s["flags"])
        wait(c, c.post(f"/api/projects/{pid}/screenplay").json())
        sp = c.get(f"/api/projects/{pid}").json()["screenplay"]
        print("   screenplay:", sp["meta"]["target_duration_sec"], "s,", sp["meta"]["voiceover_word_count"], "words; shots", [(h["id"], h["start_sec"]) for sc in sp["scenes"] for h in sc["shots"]])
        print("   screenplay flags:", [f["issue"][:70] for f in sp["flags"]])
        wait(c, c.post(f"/api/projects/{pid}/screenplay/edit", json={"request": "S2: spell out You will"}).json())
        assert "You will never" in c.get(f"/api/projects/{pid}").json()["screenplay"]["scenes"][1]["voiceover"]
        wait(c, c.post(f"/api/projects/{pid}/storyboard").json(), 600)
        sb = c.get(f"/api/projects/{pid}").json()["storyboard"]
        print("   storyboard:", sb["meta"]["panel_count"], "panels", sb["meta"]["transition_counts"])
        print("   storyboard flags:", [f"{f['panel']}: {f['issue'][:80]}" for f in sb["flags"]])
        wait(c, c.post(f"/api/projects/{pid}/storyboard/edit", json={"request": "S2.1: slow push"}).json(), 600)
        sb = c.get(f"/api/projects/{pid}").json()["storyboard"]
        assert sb["scenes"][1]["panels"][0]["camera"] == "slow push"
        for f in ("screenplay.pdf", "storyboard.pdf"):
            r = c.get(f"/api/projects/{pid}/files/{f}?download=true")
            print(f"   {f}: {r.status_code} {len(r.content)} bytes, {r.headers.get('content-disposition')}")
            assert r.status_code == 200 and r.content[:4] == b"%PDF"
        assert c.get(f"/api/projects/{pid}/panels/S2.2.svg").status_code == 200
        if video:
            wait(c, c.post(f"/api/projects/{pid}/video", json={"voice": "af_heart"}).json())
            r = c.get(f"/api/projects/{pid}/files/video.mp4?download=true")
            print(f"   video.mp4: {r.status_code} {len(r.content)} bytes")
            assert r.status_code == 200 and len(r.content) > 100_000
        print("SMOKE TEST PASSED")


if __name__ == "__main__":
    main()
