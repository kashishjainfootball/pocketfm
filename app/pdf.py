"""Screenplay and storyboard PDFs, printed with headless Chromium (Playwright)."""
import html
from pathlib import Path
from . import store

E = html.escape


def ts(t):
    return f"{int(t // 60)}:{int(t % 60):02d}"


def html_to_pdf(doc: str, out: Path, landscape=False, fmt="A4"):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        pg.set_content(doc, wait_until="load")
        pg.pdf(path=str(out), format=fmt, landscape=landscape, print_background=True,
               margin={"top": "12mm", "bottom": "12mm", "left": "12mm", "right": "12mm"})
        b.close()
    return out


def screenplay_pdf(pid: str) -> Path:
    d = store.load(pid, "screenplay.json")
    m, st = d["meta"], d["style"]
    o = [f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
body{{font-family:Inter,Arial,sans-serif;color:#2B2A33;font-size:9.6pt;line-height:1.45}}
h1{{font-size:19pt;margin:0 0 2mm;font-weight:600}} .sub{{color:#5F5E5A;margin-bottom:5mm}}
.box{{background:#F4F2EE;border-radius:6px;padding:3mm 4mm;margin-bottom:5mm}} .box p{{margin:1mm 0}}
h2{{font-size:12.5pt;margin:6mm 0 2mm;padding-bottom:1.2mm;border-bottom:1.5px solid #2B2A33;font-weight:600;break-after:avoid}}
.vo{{font-family:Georgia,serif;font-size:10.6pt;border-left:3px solid #D85A30;padding:1mm 0 1mm 4mm;margin:2mm 0 3mm;break-inside:avoid}}
.k{{color:#5F5E5A;font-size:8.6pt;text-transform:uppercase;letter-spacing:.05em;margin-top:2.5mm}}
table{{border-collapse:collapse;width:100%;font-size:8.8pt}} td,th{{border-bottom:.5px solid #0002;padding:1.4mm 1.5mm;vertical-align:top;text-align:left}}
th{{color:#5F5E5A;font-weight:500}} tr{{break-inside:avoid}} .flag{{background:#FEF3C7;color:#854F0B;border-radius:4px;padding:1.5mm 2.5mm;margin:1.5mm 0;font-size:8.8pt}}
.ost{{color:#185FA5}}</style></head><body>
<h1>Screenplay: {E(m['article_title'])}</h1>
<div class="sub">Source article: {E(m['article_url'])}<br>Screenplay rulebook v{m['rulebook_version']} · {ts(m['target_duration_sec'])} planned · {m['voiceover_word_count']} voiceover words at {m['voiceover_wpm']} wpm · 24 fps · 1920×1080</div>
<div class="box"><p><b>Style:</b> {E(st['visual_style'])}</p><p><b>Recurring anchor:</b> {E(st['recurring_anchor']['description'])}</p>
<p><b>Voice:</b> {E(st['voice'])}</p><p><b>Music bed:</b> {E(st['music_bed'])}</p><p><b>Sound effects:</b> {E(st['sfx_family'])}</p>
<p><b>Timing note:</b> times are the plan at 140 wpm; the video re-times every cut to the recorded voiceover.</p></div>"""]
    for s in d["scenes"]:
        o.append(f"<h2>{s['id']} · {E(s['section'].replace('_', ' ').capitalize())} <span style='font-weight:400;color:#5F5E5A;font-size:10pt'>{ts(s['start_sec'])}–{ts(s['end_sec'])}</span></h2>")
        o.append(f"<div class='k'>Voiceover ({E(s['source']['type'])})</div><div class='vo'>{E(s['voiceover'])}</div>" if s["voiceover"]
                 else "<div class='k'>Voiceover</div><p>None: music only.</p>")
        o.append("<div class='k'>Visual notes</div><table><tr><th style='width:9%'>Shot</th><th style='width:9%'>Time</th><th style='width:13%'>Syncs to</th><th>Frame and action</th><th style='width:13%'>Camera</th></tr>")
        for sh in s["shots"]:
            ost = f"<br><span class='ost'>On screen: “{E(sh['on_screen_text'])}”</span>" if sh.get("on_screen_text") else ""
            sy = f"“{E(sh['syncs_to'])}”" if sh.get("syncs_to") else "—"
            o.append(f"<tr><td>{sh['id']}</td><td>{ts(sh['start_sec'])} · {sh['dur_sec']}s</td><td>{sy}</td><td>{E(sh['frame'])} {E(sh['action'])}{ost}</td><td>{E(sh['camera'])}</td></tr>")
        o.append("</table>")
        o.append(f"<div class='k'>Music</div><p>{E(s['bgm']['cue'])} ({E(s['bgm']['level'])}): {E(s['bgm']['mood'])}</p>")
        sfx = "; ".join(f"{ts(x['at_sec'])} {E(x['sound'])} ({x['shot']})" for x in s.get("sfx", [])) or "None"
        o.append(f"<div class='k'>Sound effects</div><p>{sfx}</p>")
    o.append("<h2>Flags</h2><table>")
    for i, f in enumerate(d["flags"], 1):
        o.append(f"<tr><td style='width:5%'>{i}</td><td style='width:9%'><b>{E(f['scene'])}</b></td><td>{E(f['issue'])}</td></tr>")
    o.append("</table></body></html>")
    out = store.pdir(pid) / "screenplay.pdf"
    return html_to_pdf("\n".join(o), out)


def storyboard_pdf(pid: str) -> Path:
    d = store.load(pid, "storyboard.json")
    m = d["meta"]
    base = store.pdir(pid)
    o = [f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
body{{font-family:Inter,Arial,sans-serif;color:#2B2A33;font-size:7.6pt;margin:0}}
h1{{font-size:18pt;font-weight:600;margin:0 0 2mm}} .sub{{color:#5F5E5A;margin-bottom:4mm}}
.scene{{margin-top:5mm}} .sh{{display:flex;gap:4mm;align-items:baseline;border-bottom:1.5px solid #2B2A33;padding-bottom:1.5mm;margin-bottom:3mm;break-after:avoid}}
.sh h2{{font-size:12.5pt;margin:0;font-weight:600}} .sw{{width:14px;height:14px;border-radius:3px;display:inline-block;vertical-align:-2px;margin-right:2px;border:.5px solid #0002}}
.grid{{display:grid;grid-template-columns:repeat(5,1fr);gap:4mm}} .card{{break-inside:avoid;border:.5px solid #0003;border-radius:6px;overflow:hidden}}
.card svg{{width:100%;height:auto;display:block;border-bottom:.5px solid #0002}} .b{{padding:2mm 2.5mm}}
.top{{display:flex;justify-content:space-between;font-weight:600;font-size:9.5pt;margin-bottom:1mm}}
.tags span{{display:inline-block;background:#EEEDE8;border-radius:3px;padding:.3mm 1.5mm;margin:0 1mm 1mm 0;font-size:7.6pt}} .tags span.t{{background:#2B2A33;color:#fff}}
.vo{{font-style:italic}} p{{margin:.8mm 0}} .k{{color:#5F5E5A}} .flag{{background:#FEF3C7;color:#854F0B;border-radius:3px;padding:1mm 1.5mm;margin-top:1mm}}
.flags{{break-before:page}} table{{border-collapse:collapse;width:100%}} td{{border-bottom:.5px solid #0002;padding:1.5mm;vertical-align:top}}
</style></head><body><h1>Storyboard: {E(m['article_title'])}</h1>
<div class="sub">{m['panel_count']} panels · {ts(m['duration_sec'])} · 24 fps · 1920×1080 · source of truth: the screenplay · storyboard rulebook v{m['storyboard_rulebook_version']}<br>
Transitions: {', '.join(f'{k} {v}' for k, v in m['transition_counts'].items())}. Times are planned at 140 wpm; the video re-times them to the recorded voiceover.</div>"""]
    for s in d["scenes"]:
        sw = "".join(f'<span class="sw" style="background:{c}"></span>' for c in s["palette"])
        o.append(f'<section class="scene"><div class="sh"><h2>{s["scene_id"]} · {E(s["section"].replace("_", " ").capitalize())}</h2><span>{ts(s["start_sec"])}–{ts(s["end_sec"])}</span><span>{sw}</span></div>')
        o.append(f'<p class="k" style="margin-bottom:3mm">Music: {E(s["bgm"]["cue"])} ({E(s["bgm"]["level"])}) · {E(s["bgm"]["mood"])}</p><div class="grid">')
        for p in s["panels"]:
            a, t, fr = p["audio_sync"], p["transition_in"], p["framing"]
            svg = (base / p["image"]).read_text(encoding="utf-8").replace('width="1920" height="1080"', 'viewBox="0 0 1920 1080"', 1) if (base / p["image"]).exists() else ""
            sfx = "; ".join(E(x["sound"]) for x in a["sfx"]) or "none"
            tr = t["type"] + (f' {t["dur_sec"]}s' if t.get("dur_sec") else "")
            o.append(f"""<div class="card">{svg}<div class="b"><div class="top"><span>{p['panel_id']}</span><span>{ts(p['start_sec'])} · {p['dur_sec']}s</span></div>
<div class="tags"><span class="t">{p['shot_type']}</span><span>{E(fr['angle'])}</span><span>{E(p['camera'])}</span><span>in: {tr}</span></div>
<p><span class="k">Framing:</span> {E(fr['subject_placement'])}.</p><p><span class="k">Visual:</span> {E(p['visual'])}</p><p><span class="k">Motion:</span> {E(p['motion'])}</p>
{f'<p><span class="k">On screen:</span> “{E(p["on_screen_text"])}”</p>' if p.get('on_screen_text') else ''}
<p class="vo"><span class="k">VO:</span> {E(a['vo_excerpt']) or '[music only]'}</p>
<p><span class="k">Cut on:</span> “{E(a['cut_on_word'])}” · <span class="k">SFX:</span> {sfx}</p><p><span class="k">Supports:</span> {E(p.get('supports_vo', ''))}</p>
{''.join(f'<div class="flag">⚑ {E(f)}</div>' for f in p.get('flags', []))}</div></div>""")
        o.append("</div></section>")
    o.append('<section class="flags"><h2>Flags</h2><table>')
    for i, f in enumerate(d["flags"], 1):
        o.append(f'<tr><td>{i}</td><td><b>{E(str(f["panel"]))}</b></td><td>{E(f["issue"])}</td><td class="k">{"screenplay" if f.get("source") else "storyboard"}</td></tr>')
    o.append("</table></section></body></html>")
    out = base / "storyboard.pdf"
    return html_to_pdf("\n".join(o), out, landscape=True, fmt="A3")
