"""Build a HyperFrames project from the re-timed storyboard: one composition per scene, panels as timed clips,
element animations from each panel's 'anims', transitions and camera moves."""
import re
import json
import shutil
from pathlib import Path
from ..panels import render_panel

SOFT = {"DISS", "WIPE", "ZOOM", "DRAW"}
DRAW_D = 0.25


def r(x):
    return round(x + 1e-9, 3)


def tdur(p):
    t = p["transition_in"]
    if t["type"] == "DRAW":
        return DRAW_D
    return float(t.get("dur_sec") or 0.6) if t["type"] in SOFT else 0.0


def clean(w):
    return re.sub(r"[^\w,']", "", w.lower().replace("’", "'"))


def resolve(at, p):
    """Absolute time for an animation cue: seconds after the cut, or 'w:<word>[#n]'. Unknown words fall back to the cut."""
    if isinstance(at, (int, float)):
        return p["start_sec"] + float(at)
    s = str(at)
    if not s.startswith("w:"):
        try:
            return p["start_sec"] + float(s)
        except ValueError:
            return p["start_sec"]
    m = re.match(r"w:(.+?)(?:#(\d+))?$", s)
    pref, occ, n = clean(m.group(1)), int(m.group(2) or 1), 0
    for w in p["audio_sync"].get("words", []):
        if clean(w["w"]).startswith(pref):
            n += 1
            if n == occ:
                return w["at"] - 0.05
    return p["start_sec"]


def js_anim(kind, sel, t, o, pend):
    d = o.get("d"); e = o.get("ease")
    S = f'"{sel}"'; C = f'"{sel} .d"'
    if kind == "fade": return f'tl.fromTo({S}, {{opacity:0}}, {{opacity:1, duration:{d or 0.4}, ease:"power2.out"}}, {t});'
    if kind == "fadein": return f'tl.fromTo({S}, {{opacity:0}}, {{opacity:1, duration:{d or 0.8}, ease:"power1.out"}}, {t});'
    if kind == "fadeout": return f'tl.fromTo({S}, {{opacity:1}}, {{opacity:0, duration:{d or 0.4}, ease:"power2.in"}}, {t});'
    if kind == "dimto": return f'tl.to({S}, {{opacity:{o["to"]}, duration:{d or 0.6}, ease:"power2.inOut"}}, {t});'
    if kind == "blur": return f'tl.fromTo({S}, {{opacity:0, filter:"blur(8px)"}}, {{opacity:1, filter:"blur(0px)", duration:{d or 0.25}, ease:"power2.out"}}, {t});'
    if kind == "pop": return f'tl.fromTo({S}, {{opacity:0, scale:0.4, transformOrigin:"50% 50%"}}, {{opacity:1, scale:1, duration:{d or 0.45}, ease:"{e or "back.out(1.7)"}"}}, {t});'
    if kind == "tick": return f'tl.fromTo({S}, {{opacity:0, scale:0.6, transformOrigin:"0% 50%"}}, {{opacity:1, scale:1, duration:0.3, ease:"back.out(2)"}}, {t});'
    if kind == "pulse": return f'tl.fromTo({S}, {{scale:1, transformOrigin:"50% 50%"}}, {{keyframes:[{{scale:1.08, duration:0.18, ease:"power2.out"}},{{scale:1, duration:0.35, ease:"power2.inOut"}}]}}, {t});'
    if kind == "bob": return f'tl.fromTo({S}, {{y:0}}, {{keyframes:[{{y:-14, duration:0.18, ease:"power2.out"}},{{y:0, duration:0.3, ease:"power2.in"}}]}}, {t});'
    if kind == "wave": return f'tl.fromTo({S}, {{rotation:0, transformOrigin:"50% 100%"}}, {{keyframes:[{{rotation:-4, duration:0.2}},{{rotation:3, duration:0.25}},{{rotation:-2, duration:0.2}},{{rotation:0, duration:0.2}}], ease:"sine.inOut"}}, {t});'
    if kind == "rise": return f'tl.fromTo({S}, {{opacity:0, y:{o.get("dy", 60)}}}, {{opacity:1, y:0, duration:{d or 0.6}, ease:"{e or "expo.out"}"}}, {t});'
    if kind == "drop": return f'tl.fromTo({S}, {{opacity:0, y:{o.get("dy", -200)}}}, {{opacity:1, y:0, duration:{d or 0.55}, ease:"{e or "bounce.out"}"}}, {t});'
    if kind == "slidex": return f'tl.fromTo({S}, {{opacity:0, x:{o["dx"]}}}, {{opacity:1, x:0, duration:{d or 0.6}, ease:"{e or "expo.out"}"}}, {t});'
    if kind == "set_x": return f'tl.set({S}, {{x:{o["x"]}}}, {t});'
    if kind == "to_x": return f'tl.to({S}, {{x:{o["x"]}, duration:{d or 0.6}, ease:"{e or "power2.inOut"}"}}, {t});'
    if kind == "grow": return f'tl.fromTo({S}, {{scaleX:0, transformOrigin:"{o.get("origin","0% 50%")}"}}, {{scaleX:1, duration:{d or 0.6}, ease:"{e or "power3.out"}"}}, {t});'
    if kind == "flip": return f'tl.fromTo({S}, {{scaleX:0, transformOrigin:"50% 50%"}}, {{scaleX:1, duration:0.4, ease:"power3.out"}}, {t});'
    if kind == "squeeze": return f'tl.fromTo({S}, {{scaleX:1.35, transformOrigin:"50% 50%"}}, {{scaleX:1, duration:0.6, ease:"expo.out"}}, {t});'
    if kind == "spin": return f'tl.fromTo({S}, {{rotation:0, transformOrigin:"50% 50%"}}, {{rotation:{o["deg"]}, duration:{r(pend - t)}, ease:"none"}}, {t});'
    if kind == "drift": return f'tl.fromTo({S}, {{x:0}}, {{x:{o["dx"]}, duration:{r(pend - t)}, ease:"none"}}, {t});'
    if kind == "dash": return f'tl.fromTo("{sel} circle", {{attr:{{"stroke-dasharray":"{o["from"]}"}}}}, {{attr:{{"stroke-dasharray":"{o["to"]}"}}, duration:{d or 2}, ease:"power1.inOut"}}, {t});'
    if kind == "ring": return f'tl.fromTo({S}, {{opacity:0, scale:0.7, transformOrigin:"50% 50%"}}, {{opacity:1, scale:1, duration:0.6, ease:"expo.out"}}, {t});'
    if kind == "popst":
        sp = o.get("spread", 1.0)
        return f'tl.fromTo({C}, {{opacity:0, scale:0, transformOrigin:"50% 50%"}}, {{opacity:1, scale:1, duration:0.32, ease:"back.out(2)", stagger:{{amount:{sp}}}}}, {t});'
    if kind == "popst_cards":
        return f'tl.fromTo("{sel} > g", {{opacity:0, y:30}}, {{opacity:1, y:0, duration:0.4, ease:"expo.out", stagger:{{amount:{o.get("spread",1)}}}}}, {t});'
    if kind == "dealst":
        return f'tl.fromTo({C}, {{opacity:0, x:-260, y:80, rotation:-10, transformOrigin:"50% 50%"}}, {{opacity:1, x:0, y:0, rotation:0, duration:0.5, ease:"expo.out", stagger:{{amount:{o.get("spread",1)}}}}}, {t});'
    if kind == "evdrop":
        return f'tl.fromTo("{sel} .ev", {{opacity:0, y:-40}}, {{opacity:0.8, y:0, duration:0.35, ease:"bounce.out", stagger:{{amount:{o.get("spread",2)}}}}}, {t});'
    if kind == "shimmer":
        return f'tl.fromTo({C}, {{opacity:0}}, {{opacity:1, duration:0.25, ease:"power1.out", stagger:{{amount:{o.get("spread",0.8)}}}}}, {t});'
    if kind == "ripple":
        return f'tl.fromTo({C}, {{opacity:0, scale:0.6, transformOrigin:"50% 50%"}}, {{opacity:1, scale:1, duration:0.9, ease:"expo.out", stagger:{o.get("each",0.25)}}}, {t});'
    if kind == "gather":
        sp = o.get("spread", 400)
        return (f'tl.fromTo({C}, {{x:(i)=>Math.sin(i*12.9898)*{sp}, y:(i)=>Math.cos(i*78.233)*{sp*0.6}, opacity:0.2}}, '
                f'{{x:0, y:0, opacity:1, duration:{d or 1.2}, ease:"power3.out", stagger:{{amount:0.3}}}}, {t});')
    if kind == "hesitate":
        return f'tl.fromTo({S}, {{x:0}}, {{keyframes:[{{x:{o["dx"]}, duration:0.5, ease:"power2.out"}},{{x:{o["dx"]*0.55}, duration:0.4, ease:"power2.inOut"}},{{x:{o["dx"]*0.8}, duration:0.5, ease:"power2.inOut"}}]}}, {t});'
    return None



def build(sb, out: Path, audio: bool = True):
    """Write index.html + compositions/*.html into out (a HyperFrames project)."""
    comp = out / "compositions"
    if comp.exists():
        shutil.rmtree(comp)
    comp.mkdir(parents=True)
    (out / "hyperframes.json").write_text(json.dumps({"paths": {"blocks": "compositions", "components": "compositions/components", "assets": "assets"}, "media": {"autoProxy": True}}, indent=2))
    (out / "meta.json").write_text(json.dumps({"id": out.name, "name": out.name}))
    (out / "package.json").write_text(json.dumps({"name": "sherpa-video", "private": True, "type": "module"}, indent=2))
    scenes = sb["scenes"]
    film_end = sb["meta"]["duration_sec"]
    hosts = []
    for si, sc in enumerate(scenes):
        sid = sc["scene_id"].lower()
        ps = sc["panels"]
        D0 = 0.0 if si == 0 else tdur(ps[0])
        hs = max(0.0, ps[0]["start_sec"] - D0)
        he = ps[-1]["end_sec"]
        clips, tw = [], []
        for k, p in enumerate(ps):
            cid = f"{sid}-p{k + 1}"
            t = p["transition_in"]["type"]
            first = si == 0 and k == 0
            Dk = 0.5 if first else tdur(p)
            a = 0.0 if first else max(hs, p["start_sec"] - (Dk if t in SOFT else 0))
            ls, dur = r(a - hs), r(p["end_sec"] - a)
            occl = " data-layout-allow-occlusion" if t in SOFT else ""
            body, _ = render_panel(p, p["palette"][0])
            body = body.replace('width="1920" height="1080"', 'width="1920" height="1080" preserveAspectRatio="xMidYMid slice"', 1)
            clips.append(f'''    <div id="{cid}" class="clip panel" data-start="{ls}" data-duration="{dur}" data-track-index="{k % 2}" style="z-index:{k + 1}" data-panel="{p['panel_id']}"{occl}>
      <div id="{cid}-cam" class="cam" style="background:{p['palette'][0]}"><div id="{cid}-lens" class="lens">{body}</div></div>
    </div>''')
            sel = f"#{cid}-cam"
            if first:
                tw.append(f'tl.fromTo("{sel}", {{opacity:0}}, {{opacity:1, duration:0.5, ease:"power1.out"}}, {ls});')
            elif t == "DISS":
                tw.append(f'tl.fromTo("{sel}", {{opacity:0}}, {{opacity:1, duration:{Dk}, ease:"power1.inOut"}}, {ls});')
            elif t == "WIPE":
                tw.append(f'tl.fromTo("{sel}", {{clipPath:"circle(0% at 50% 50%)"}}, {{clipPath:"circle(75% at 50% 50%)", duration:{Dk}, ease:"power2.inOut"}}, {ls});')
            elif t == "ZOOM":
                tw.append(f'tl.fromTo("{sel}", {{opacity:0, scale:1.25, filter:"blur(10px)"}}, {{opacity:1, scale:1, filter:"blur(0px)", duration:{Dk}, ease:"expo.out"}}, {ls});')
            elif t == "DRAW":
                tw.append(f'tl.fromTo("{sel}", {{opacity:0, filter:"blur(6px)"}}, {{opacity:1, filter:"blur(0px)", duration:{Dk}, ease:"power2.out"}}, {ls});')
            cam = p["camera"]
            cs, cd, L = r(p["start_sec"] - hs), r(p["end_sec"] - p["start_sec"]), f"#{cid}-lens"
            if cam == "slow push":
                tw.append(f'tl.fromTo("{L}", {{scale:1}}, {{scale:1.04, duration:{cd}, ease:"power1.inOut", transformOrigin:"50% 50%"}}, {cs});')
            elif cam == "slow pull out":
                tw.append(f'tl.fromTo("{L}", {{scale:1.05}}, {{scale:1, duration:{cd}, ease:"power1.inOut", transformOrigin:"50% 50%"}}, {cs});')
            elif cam == "slow pan":
                tw.append(f'tl.fromTo("{L}", {{scale:1.06, x:50}}, {{scale:1.06, x:-50, duration:{cd}, ease:"power1.inOut", transformOrigin:"50% 50%"}}, {cs});')
            ids = {re.sub(r"[^a-zA-Z0-9_-]", "-", str(e.get("id")))[:40] for e in p.get("elements", [])}
            ids |= {f"{i}-{s}" for e in p.get("elements", []) if e.get("fn") == "dot_grid" for i in [re.sub(r"[^a-zA-Z0-9_-]", "-", str(e.get("id")))[:40]] for s in ("base", "solid", "band")}
            for an in p.get("anims", []):
                el = re.sub(r"[^a-zA-Z0-9_-]", "-", str(an.get("el")))[:40]
                if el not in ids:
                    continue
                ta = min(max(resolve(an.get("at", 0), p), p["start_sec"] - 0.2), p["end_sec"] - 0.2)
                o = dict(an.get("opts") or {})
                if an.get("kind") == "dash":
                    o.setdefault("from", "0 2000"); o.setdefault("to", "1600 2000")
                o.setdefault("dx", -300); o.setdefault("x", 0); o.setdefault("deg", 10); o.setdefault("to", 0.4)
                try:
                    js = js_anim(an.get("kind"), f"#{cid} [data-el='{el}']", r(ta - hs), o, r(p["end_sec"] - hs))
                except Exception:
                    js = None
                if js:
                    tw.append(js)
            if si == len(scenes) - 1 and k == len(ps) - 1:
                tw.append(f'tl.to("{sel}", {{opacity:0, duration:1.2, ease:"power1.in"}}, {r(p["end_sec"] - 1.2 - hs)});')
        nl = chr(10)
        doc = f'''<template>
  <style>
    #root {{ position: absolute; inset: 0; overflow: hidden; }}
    .panel {{ position: absolute; inset: 0; }}
    .cam {{ position: absolute; inset: 0; overflow: hidden; }}
    .lens {{ position: absolute; inset: 0; }}
    .lens svg {{ position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; display: block; overflow: visible; }}
  </style>
  <div id="root" data-composition-id="{sid}" data-width="1920" data-height="1080" data-layout-allow-overflow data-layout-allow-overlap>
{nl.join(clips)}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    {(nl + "    ").join(tw)}
    window.__timelines["{sid}"] = tl;
  </script>
</template>
'''
        (comp / f"{sid}.html").write_text(doc, encoding="utf-8")
        hosts.append((sid, hs, he))
    aud = ""
    if audio:
        aud = "".join(f'''
      <audio id="{n}" class="clip" src="assets/audio/{n}.wav" data-start="0" data-duration="{r(film_end)}" data-track-index="{2 + i}" data-volume="1"></audio>''' for i, n in enumerate(("vo", "music", "sfx")))
    host_tags = chr(10).join(f'      <div id="{sid}" data-composition-id="{sid}" data-composition-src="compositions/{sid}.html" data-start="{r(hs)}" data-duration="{r(he - hs)}" data-track-index="{i % 2}" data-track-kind="graphics" data-width="1920" data-height="1080" style="z-index:{i + 1}"></div>' for i, (sid, hs, he) in enumerate(hosts))
    index = f'''<!doctype html>
<html lang="en" data-resolution="landscape">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1920, height=1080" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: 1920px; height: 1080px; overflow: hidden; background: #000; }}
      #ground {{ position: absolute; inset: 0; background: #000; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{r(film_end)}" data-fps="24" data-width="1920" data-height="1080">
      <div id="ground"></div>
{host_tags}{aud}
    </div>
    <script>
      window.__timelines = window.__timelines || {{}};
      window.__timelines["main"] = gsap.timeline({{ paused: true }});
    </script>
  </body>
</html>
'''
    (out / "index.html").write_text(index, encoding="utf-8")
    return out
