# Sherpa explainer storyboard rulebook

**Version 0.2.** Use this together with the screenplay rulebook (v0.3).

**Changes in 0.2:** frame rate fixed at 24 fps (Camera and motion rule 4); music level follows the screenplay rulebook's 19–20 dB under the voice (Audio sync rule 4). The screenplay is the source of truth: the storyboard decides how each shot is framed, cut and timed, never what it says.

It's based on frame-by-frame ffmpeg analysis of the 4 TED-Ed reference videos in `Videos\ted-ed-reference` (A: calm under pressure, B: critical thinking, C: presenting ideas, D: Epstein). That analysis covered:
- a scene-change score logged for every frame
- each visual change sorted into hard cuts and soft transitions
- before-and-after frame pairs at 41 sampled transitions, which I looked at directly

---

## Rule zero: the screenplay is the source of truth

1. **One panel per screenplay shot,** with the same ID (`S4.3` becomes panel `S4.3`), the same order and the same sync word. You may add **sub-panels** (`S4.3b`) to show the key poses inside one shot, but never to add content. The only timing change allowed is the phrase snap in Audio sync rule 1.
2. **Preserve meaning.** A panel may only show what the shot's screenplay description and its voiceover say. If the drawing needs a detail the screenplay doesn't give (a pose, a prop, a background), it must be neutral and carry no new facts.
3. **No invented facts, examples or concepts.** No new show titles, numbers, names, logos, interface screens, quotes or statistics. Any on-screen text must already be in the screenplay's `on_screen_text` or voiceover.
4. **Every visual supports its voiceover.** Each panel records `supports_vo`: the exact words it illustrates. A panel that illustrates nothing in the voiceover is an error. Pure transitions are exempt and are marked `supports_vo: "(transition)"`.
5. **Carry the screenplay's flags forward,** and add a storyboard flag for anything the drawing has to decide on its own (a metaphor choice, an ambiguous action).

---

## What the reference videos show

| Measurement | A | B | C | D | Rule |
|---|---|---|---|---|---|
| Hard cuts | 29 | 38 | 33 | 1 | Hard cut is the default |
| Soft transitions (dissolve, morph, wipe, zoom-through) | 11 (28%) | 10 (21%) | 14 (30%) | 8 (89%) | 20–30% of transitions are soft. They mark sections, time passing or one idea turning into another |
| Median soft-transition length | 0.96 s | 2.77 s (camera moves) | 0.83 s | 0.67 s | Soft transitions last 0.5–1.0 s. Camera moves can take longer |
| Median time to the next visual change | 3.2 s | 4.4 s | 3.1 s | 20.5 s* | Something new every 3–5 s |
| Longest hold with no motion | 3.8 s | 4.5 s | 8.3 s | 5.1 s | Never hold a still frame longer than about 4 s. Add secondary motion (a blink, a drifting dot, a slow push) |

\*D works as one continuous drawing that keeps transforming, so its "changes" happen inside the frame rather than as cuts.

**What the transition frames show:**
- **Background color changes on the cut** (A, C). A new idea usually means a new flat background color.
- **Shape wipes** (C). A circle or burst grows to fill the frame and becomes the next background. Footage is revealed through a circular iris.
- **Pattern zoom** (A). One figure multiplies into a tiled pattern, then the camera zooms into one copy, or out of it.
- **Push into a detail** (A). The camera pushes into an extreme close-up of a detail, and that close-up becomes the next shot.
- **Dissolves and draw-ons** (D). One drawing cross-dissolves into the next, or new lines are drawn onto the paper.
- **Coverage** (B). Wide establishing shot → two-shot → alternating medium close-ups between speakers → inserts for objects.

---

## 1. Shot types

Each panel uses one of these:

| Code | Name | Use it for | Seen in |
|---|---|---|---|
| EWS | Extreme wide | Scale and crowds, "everyone" | B (armies), C (stage) |
| WS | Wide | Establishing a place or the whole system, such as the full loop diagram | B, D |
| FS | Full shot | The anchor character head to toe with a prop. Our default for the writer | A, D |
| MS | Medium | Character from the waist up, interacting with an object | A, B |
| MCU / CU | Medium close-up / close-up | Reactions and decisions: a face, one dot | A, B |
| ECU | Extreme close-up | One detail that carries the point, such as a gap between cards or a checkbox | A |
| INS | Insert | A single object filling the frame: phone, card, meter | B (book), C |
| GFX | Graphic | Diagram, dot grid or icon on a flat field, centered | C |
| TXT | Title or text card | Quote cards, section titles, the end card | A, B, C, D |

Rules:
1. **Start each section wide, then move in.** The first panel of a section is WS, FS or GFX, so the viewer knows where they are. Later panels go tighter.
2. **Push in for the key line.** The panel carrying a section's main claim or number is a CU, ECU, INS or centered GFX.
3. **Change shot size across a cut.** When two shots are cut together, they should differ by at least one size step. Two cuts of the same size feel like a jump cut, unless it's a deliberate match cut.
4. **Numbers get their own frame.** A number on screen gets an INS or GFX panel, with nothing else competing.

## 2. Framing and composition

1. **One focal point per panel.** Everything else is plain background or a faded secondary element.
2. **Center for statements, thirds for relationships.** Graphics, text cards and single subjects sit centered (C). A character beside an object sits on the left or right third, facing into the frame (A, B).
3. **Keep 20–40% of the frame empty,** so the frame reads at a glance on a phone (D is the extreme case).
4. **Eye-level camera** by default. Use a high angle or top-down view only for systems and crowds, such as the loop diagram or a field of dots.
5. **Keep screen direction consistent.** Progress moves left to right: episode cards, timelines, a series reaching listeners. Stopping or leaving moves right to left.
6. **Title-safe area:** text stays inside the central 80% of the frame. Text is at least 4% of frame height.
7. **Flat backgrounds.** Each section has its own palette (screenplay `style.palette.sections`). The background color changes at section boundaries, not inside a section.

## 3. Transitions

| Code | Transition | When | Length |
|---|---|---|---|
| CUT | Hard cut | Default, within a section | 0 |
| MATCH | Match cut (a shape or position carries across the cut) | Continuity within a section, such as dots in a ring cutting to dots in a grid | 0 |
| DISS | Cross-dissolve | Time passing (night → morning) or a quote turning into an image | 0.5–1.0 s |
| WIPE | Shape or color wipe (a circle or the next palette grows to fill the frame) | **Section boundaries.** It carries the palette change | 0.6–1.0 s |
| ZOOM | Zoom-through (push into a detail that becomes the next frame) | Going from the system to an individual | 0.5–1.0 s |
| DRAW | Draw-on (new elements build up on the same frame) | Lists and step-by-step build-ups inside one shot | per item |

Rules:
1. **Mostly cuts: 20–30% of transitions are soft** (A, B and C measured 21–30%). Soft transitions are for section changes, time passing and transformations, never decoration.
2. **Every section boundary is a WIPE** into the next section's palette (or a DISS for the cold open and the outro).
3. **Cut on the first word of a phrase** (see Audio sync). A soft transition should **finish** by the first word of the next phrase, so it starts slightly before it.
4. **A list builds up in place** (DRAW) rather than cutting to a new frame for each item, as C does with its numbered talk types.

## 4. Camera and motion

1. Camera moves: `static`, `slow push` (2–5% scale per second), `slow pull`, `slow pan`. Use them one at a time, with no combined moves.
2. **No dead frames.** Any panel longer than 4 s needs secondary motion: an idle character blink, dots drifting, a slow push. The longest true holds measured were 3.8–5.1 s.
3. Characters enter and exit along the screen direction in Framing rule 5.
4. **Frame rate: 24 fps at 1920×1080,** as measured in all four references. Panel times and transition lengths are rounded to whole frames (1/24 s) when rendered.

## 5. Continuity

1. **The anchor** (the writer) keeps the same design, colors and proportions in every panel.
2. **Recurring motifs** (listener dots, rings, episode cards) keep the same shape and color for the same meaning everywhere. In this video, a grey dot means not reached, a lit dot means listening, and a dimmed dot means stopped.
3. **Callbacks reuse the framing.** When the screenplay calls back to an earlier image, such as the ink dot of the cold open returning in the close, reuse that panel's framing exactly.

## 6. Audio sync

1. **The voiceover is the clock, and cuts land on phrase starts.** In the references, 41–75% of cuts fell on the start of a spoken line, against 27–36% by chance.
   - A panel starts on its screenplay `syncs_to` word.
   - If that word is mid-phrase, and the phrase starts at most 4 words earlier, move the cut back to the phrase start. This only works if the previous panel still keeps at least 1.7 s. The picture then arrives slightly before its keyword, which rule 2 allows.
   - If the cut can't be moved, leave it on the keyword and flag it for the screenplay to re-time.
   - The last panel of a section runs through the section pause, and the WIPE happens inside that pause.
2. **Show it as you say it.** The element named in the voiceover appears on the word, or up to 0.3 s before. Never after.
3. **Sound effects attach to frames.** Each effect is listed in the panel where its action happens, with its time.
4. **Music events attach to section boundaries.** Dips, phrase changes and swells sit on the WIPE panel at the start of the section. The bed sits about 19–20 dB under the voice (screenplay rulebook v0.3).
5. **On-screen text arrives on its spoken word** and stays at least 1.5 s, or the whole panel if that's shorter.

## 7. What each panel records (JSON)

```json
{
  "panel_id": "S4.3",
  "screenplay_shot": "S4.3",
  "start_sec": 54.9,
  "dur_sec": 3.9,
  "end_sec": 58.8,
  "shot_type": "WS | FS | MS | MCU | CU | ECU | INS | GFX | TXT | EWS",
  "framing": { "subject_placement": "center | left third | right third (+ what sits where)", "angle": "eye level | high | top-down", "negative_space": "", "screen_direction": "" },
  "camera": "static | slow push | slow pull | slow pan",
  "transition_in": { "type": "CUT | MATCH | DISS | WIPE | ZOOM | DRAW", "dur_sec": 0 },
  "visual": "what the panel shows",
  "motion": "what moves inside the panel",
  "on_screen_text": "",
  "palette": ["#hex"],
  "audio_sync": {
    "vo_excerpt": "words spoken during this panel",
    "sync_word": "screenplay keyword", "sync_at_sec": 0,
    "cut_on_word": "first word on this panel (after phrase snap)", "cut_at_sec": 0,
    "supports_vo": "the words this visual illustrates",
    "sfx": [{ "at_sec": 0, "sound": "" }],
    "bgm": ""
  },
  "image": "panels/S4.3.png",
  "flags": []
}
```

The file wraps panels in `scenes[]` (scene ID, section, start and end times, voiceover, music, palette, screenplay flags). `meta` and `style` sit above them, and a combined `flags[]` list sits at the end.

## 8. Checks before handing over
- The panel count, order and sync words match the screenplay. Timings move only by the phrase snap, and the timeline has no gaps or overlaps.
- Every panel has a non-empty `supports_vo`.
- Every number or name on screen appears in the screenplay.
- 20–30% of transitions are soft (DISS, WIPE or ZOOM), and every section boundary inside the body is a WIPE.
- No still frame lasts more than about 4 s without motion.
