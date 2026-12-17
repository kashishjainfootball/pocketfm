# Sherpa explainer screenplay rulebook

**Version 0.3.** Based on all 4 TED-Ed reference videos in `Videos\ted-ed-reference`, and on review of the first Sherpa video.

**Changes in 0.3:** frame rate fixed at 24 fps (Visual notes rule 12), and the music bed lowered to about 19–20 dB under the voice (Background music rule 2), after the first video's bed at 15 dB read as too loud.

| # | Video | Length | Narration | Visual style |
|---|---|---|---|---|
| A | How to stay calm under pressure | 4:28 | 597 words · 152 wpm | Flat 2D characters, bold 3-color palette |
| B | This tool will help improve your critical thinking | 5:19 | 659 words · 134 wpm | Soft 2D, warm muted palette, recurring cast |
| C | How to present your ideas effectively | 6:33 | 833 words · 139 wpm | Motion graphics, kinetic type, archival footage |
| D | The best way to become good at something… (Epstein) | 5:46 | 1,057 words · 200 wpm | Hand-drawn line art, one recurring character |

D is an animated version of a TEDx talk, spoken by the speaker himself. Its 200 words per minute is a live-talk pace, so it is left out of the pacing rules. It still counts for structure and visuals.

### How these rules were measured
- **Narration:** taken from the human-made subtitle files, which give words, timing and words per minute.
- **Picture:** ffmpeg scene-cut detection on every frame, plus contact sheets with one frame every 8–10 seconds.
- **Sound:** per-frame loudness from the audio track, cross-checked against the subtitle timing.
- **Gaps:** music and sound effects were not separated into stems (see the music and sound-effect sections), so every sound-effect rule is marked provisional.

---

## Rule zero: fidelity (overrides everything below)

1. Every fact, number, name, quote and example must come from the source article. Style rules never justify adding content.
2. Tag each voiceover line `source: quote | paraphrase | connective`. A `connective` line is a transition with no factual claim.
3. Flag anything you are not sure about. If a line simplifies, merges or reorders the article's claims, or you aren't sure the article supports it, add it to `flags` with the reason. Never guess.
4. Visuals may invent characters, settings and metaphors. They must never show a fact the narration doesn't say: no made-up show titles, numbers, logos or real people's faces.
5. A quote card may only use a line copied word for word from the article. Never attribute a quote to someone unless the article does.
6. If the article has fewer examples than the template needs, use fewer scenes. Never invent an example to fill a slot.

---

## What all four have in common

| Pattern | Evidence | Rule |
|---|---|---|
| Opening card | Three videos open on a quote card on white, and D opens on an "adaptation of a TEDx talk" card. Each card is followed by the same 6-second branded music sting | Open with a 5–7 s title or article-quote card under our own music sting |
| Vivid first line | A: "your favorite athlete…" · B: a philosopher on trial · C: "conjure up an exciting idea" · D: the "10,000 hours rule" | Start with a concrete moment or a belief the viewer already holds, not a definition |
| Central question early | Asked at 0:28–0:45 in every video | Name the problem and ask the question within 45 s |
| Labeled sections | A: two theories plus three strategies · B: method, example, history · C: three numbered talk types · D: kind vs wicked environments | Use 2–3 named sections, each idea followed straight away by one concrete example |
| Signposting | "First… Secondly… Thirdly", "1. The Wonder Walk", "In the 19th century…" | Use explicit counters or time markers |
| Practical turn | A: three strategies · B: what makes a good teacher · C: mix and match · D: take the "Roger path" | End the body with actions taken from the article |
| Callback close | A: rewrites "practice makes perfect" · B: returns to the trial · D: Tiger vs Roger, birds vs frogs | The last line echoes the opening image or idea |
| Hedged certainty | "research suggests", "historians believe", "may", "often" | Keep the article's own level of certainty |
| Outro | 14–26 s of music with an end card after the last line | 10–15 s music-only outro with the end card |

---

## Template for a 3–4 minute video

At about 140 words per minute, the narration is **420–520 words**, plus the cold open and the outro.

| # | Section | Time | Words | Job |
|---|---|---|---|---|
| 0 | Cold open | 0:00–0:07 | 0 | Title or article-quote card, music sting |
| 1 | Hook | 0:07–0:30 | 50–60 | A specific moment from the article, told in second person |
| 2 | Question | 0:30–0:45 | 30–40 | Name the problem and ask the central question |
| 3 | Section A | 0:45–1:35 | 110–130 | Key point, then an example from the article |
| 4 | Section B | 1:35–2:25 | 110–130 | Key point(s), each with an example |
| 5 | Apply | 2:25–3:15 | 90–110 | Numbered actions from the article |
| 6 | Close | 3:15–3:35 | 30–45 | Call back to the hook and restate the core idea |
| 7 | Outro | 3:35–3:50 | 0 | Music up, end card with the article title and URL |

---

## Voiceover

1. **Narrator:** one calm, warm, curious voice, like a knowledgeable friend, never a salesperson. Address the viewer as "you".
2. **Pace:** 135–150 words per minute (A, B and C measured 134–152).
3. **Delivery:** almost no silence. A, B and D have at most one pause longer than 0.8 s. Rhythm comes from short clauses, not pauses.
4. **Line length:** 8–20 words per sentence, broken into chunks of 2–4 seconds. Each chunk should be speakable in one breath.
5. **Section changes:** the only planned pauses, 0.5–1.5 s each. The music fills them (see Synchronization).
6. **Certainty:** carry the article's hedges over word for word ("often", "may", "most"). Never upgrade "often" to "always".
7. **Vocabulary:** plain words. Explain any Pocket FM term the first time it appears. No hype words ("amazing", "secret", "hack") and no exclamation marks.
8. **Signposts:** say counters out loud ("First…", "Second…", "Number three…") so the structure is heard, not just seen.
9. **Questions:** pose one central question early. Use at most 1–2 rhetorical questions later (as D does: "Which one of these sounds like the world we're living in?").
10. **No filler:** every line is a claim, an example or a transition.

## Visual notes

1. **One style per video.** The four references use flat 2D, soft 2D, motion graphics and line art. Pick one and never mix styles inside a video, apart from inserted real footage (see 8).
2. **Limited palette:** 3–4 flat colors plus a neutral background. No gradients and no photo-realism.
3. **Color by section.** C gives each section its own color world: pink, then peach, purple and blue. Use a palette shift to mark each new section.
4. **A recurring anchor.** A, B and D keep the same character(s) throughout, and D uses a man in an armchair as a frame device. Use one "writer" character (or a motif such as a headphone icon or waveform) who returns in every section.
5. **Literal, then metaphor.** Show the literal action first, then make abstract ideas physical. In A, scribbles stand for anxious thoughts, staring eyes for judgment, juggled balls for memory load. In D, birds and frogs stand for two kinds of thinkers.
6. **One idea per frame.** A simple background and a single focal point. Point attention at it with an accent color, as D does with red and green on line art.
7. **On-screen text is rare and purposeful:** only section titles ("THE DYNAMIC DEMO"), single key words ("vision", "compelling?") or labels for people and numbers ("Sushi Master, 70 years of experience"). Any number on screen must also be spoken and must come from the article.
8. **Real footage or screenshots** are allowed only when the article names the thing (C inserts clips of the talks it cites). For Sherpa, that means screenshots of the Sherpa or Pocket FM interface only if the article describes them. Otherwise, illustrate.
9. **Shot rhythm:** a new visual idea every 3–5 s. Median hard-cut length was 2.8–4.2 s in A, B and C. D cuts rarely (a 24 s median) and transforms one drawing into the next instead. Either method works, but a static frame should never last more than about 6 s.
10. **Camera:** mostly static frames, slow push-ins and simple pans. No shaky or 3D camera moves.
11. **For each shot, the visual note gives:** the frame (what is seen), the action (what moves), the text on screen, the camera move, and a `syncs_to` word in the voiceover.
12. **Frame rate and size: 24 fps, 1920×1080.** All four references measured 24 fps. Every timing in the screenplay, storyboard and video is planned and rendered at 24 fps.

## Background music

1. **One bed for the whole video.** In every reference, music runs under the entire narration, with almost no true silence.
2. **Level under the voice:** about **19–20 dB** below the voice. The references measured 12–16 dB (B, C and D at 12, 16 and 15 dB), but 15 dB read as too loud under our narration, so the house level is lower. A sparser bed about 25 dB down (as in A) suits calm or emotional topics.
3. **Intro:** music at full level with the opening card for 5–7 s, then it drops to the bed level as the first word starts.
4. **Outro:** after the last line, the music comes back up to about 4–12 dB below where the voice peaked (about 7 dB in the first Sherpa video), for 10–15 s under the end card. All four references do this.
5. **Section changes:** the bed briefly dips or breaks for about 1–2 s, then picks up again, sometimes with a new phrase or instrument. The level dropped to between −38 and −52 dB at section boundaries in A, C and D.
6. **Character:** light, curious and rhythmic, not dramatic. No vocals, no lyrics and no heavy drops. Mood can shift by section (tension for the "problem", lift for the "apply" section) without changing genre.
7. **Notes the music cue gives:** `cue` (start, continue, dip, swell, change, out), `mood` and `level` (bed or up).

## Sound effects (provisional, not measured yet)

The music and effects couldn't be separated here: there was no network access to install a stem separator. These rules come from the visuals, and should be checked once BandIt v2 is run on the four videos.

1. **Sparse and tied to action.** A sound effect accompanies a visible action (a pop, a swoosh, a click, a page turn, a phone buzz). Never use one without a matching visual.
2. **Use them for punctuation:** an object appearing, a word landing, a transition, the reveal of a number.
3. **Keep them quieter than the voice,** and never put one on top of a key word in the narration.
4. **Allow 2–6 effects per scene.** Silence from effects is fine, because the music bed carries the scene.
5. **Use one sound family per video** (paper and pencil sounds for line art, soft synth blips for motion graphics) so effects feel part of the style.

## Synchronization

How the four layers work together, measured across the references:

1. **Narration is the master clock.** Everything else is timed to voiceover words, not to fixed seconds.
2. **Cuts land on spoken lines.** In A and D, 72–75% of hard cuts fell within 0.5 s of the start of a subtitle line, against about 35% by chance. In B and C the figure was 41%, against 27–29%. Rule: start each new shot on the first word of a phrase, ideally a sentence.
3. **Show it as you say it.** The visual for a noun or action appears on the word that names it, or up to 0.3 s before. Never after.
4. **Lists are synced item by item.** For "First… Second… Third…", each item gets its own shot or reveal on its counter word.
5. **Section changes are synced on every layer:** voice pause (0.5–1.5 s), music dip or phrase change, palette shift, and in C a title card. All four happen together.
6. **Numbers get emphasis on every layer:** spoken, shown as on-screen text, and optionally given a small sound effect on the reveal.
7. **Sound effects follow the picture, not the voice.** An effect fires on the frame where its action happens.
8. **Bookends:** the music is full under the opening card and comes back up for the outro. The narration never plays over either.
9. **In the JSON:** each shot gets `syncs_to` (a word from the voiceover) and `start_sec`. Each effect gets `at_sec` and the shot it belongs to. Each scene's `bgm.cue` marks dips and swells at section boundaries.

---

## JSON output (for video generation tools)

```json
{
  "meta": {
    "rulebook_version": "0.3",
    "fps": 24,
    "resolution": [1920, 1080],
    "article_url": "",
    "article_title": "",
    "target_duration_sec": 210,
    "voiceover_word_count": 0,
    "voiceover_wpm": 140
  },
  "style": {
    "visual_style": "flat 2D | soft 2D | motion graphics | line art",
    "palette": { "base": "#hex", "sections": { "A": ["#hex", "#hex"], "B": ["#hex", "#hex"] } },
    "recurring_anchor": { "id": "writer", "description": "" },
    "voice": "single narrator; calm, warm, curious; 140 wpm",
    "music_bed": "about 19–20 dB under the voice",
    "sfx_family": ""
  },
  "scenes": [
    {
      "id": "S1",
      "section": "cold_open | hook | question | explain | apply | close | outro",
      "start_sec": 0,
      "end_sec": 7,
      "voiceover": "",
      "source": { "type": "quote | paraphrase | connective", "evidence": "exact article text, or empty for connective" },
      "shots": [
        {
          "id": "S1.1",
          "start_sec": 0,
          "dur_sec": 4,
          "syncs_to": "word in the voiceover that triggers this shot",
          "frame": "what is seen",
          "action": "what moves",
          "on_screen_text": "",
          "camera": "static | slow push | pan"
        }
      ],
      "bgm": { "cue": "start | continue | dip | swell | change | out", "mood": "", "level": "bed | up" },
      "sfx": [{ "at_sec": 0, "shot": "S1.1", "sound": "" }],
      "flags": []
    }
  ],
  "flags": [{ "scene": "S3", "issue": "", "reason": "" }]
}
```

---

## Still to verify
- Sound-effect density and type: run BandIt v2 (dialogue, music and effects separation) on the four videos.
- Music level under the voice is estimated from the quietest moments between words, so treat it as ±3 dB.
