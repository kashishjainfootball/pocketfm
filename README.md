# Sherpa article → video

A local web app that turns a [Pocket FM Sherpa Academy](https://sherpa.pocketfm.com/academy) article into a 3–4 minute animated explainer video, one approved step at a time:

1. **Article link**: paste a Sherpa Academy link (anything else is rejected with a reason).
2. **Summary**: core idea, key points and examples, under 500 words, each backed by a quote from the article.
3. **Screenplay**: scene by scene, with voiceover, visual notes, music, sound effects and timing, plus flags. You can edit it in plain words. **Download: screenplay PDF.**
4. **Storyboard**: one drawn panel per shot, with timing, shot type, framing, transition and audio sync, and flags. You can edit it too. **Download: storyboard PDF.**
5. **Video**: Kokoro voiceover, cuts re-timed to the spoken words with Whisper, panels animated with HyperFrames, synthesized music and sound effects, mixed to -16 LUFS with captions. **Download: MP4 (1920×1080, 24 fps, mobile-ready).**

Every step follows the rulebooks in `app/rulebooks/` and the fidelity rule: stay true to the article, invent nothing, flag anything uncertain.

## What you need

| Tool | Why | Install on Windows (PowerShell) |
|---|---|---|
| Python 3.10 or newer | runs the app | `winget install Python.Python.3.12` |
| Node.js 22 or newer | HyperFrames renders the video | `winget install OpenJS.NodeJS.LTS` |
| ffmpeg | mixing and export | `winget install Gyan.FFmpeg` |
| An Anthropic API key | Claude writes the summary, screenplay and storyboard | [console.anthropic.com](https://console.anthropic.com) |

After installing, close PowerShell and open a new window so the new commands are found.

## Set up (once)

```powershell
git clone https://github.com/kashishjainfootball/pocketfm.git
cd pocketfm
.\setup.ps1
```

`setup.ps1` creates a Python virtual environment, installs the packages, installs the headless browser used for PDFs, and creates a `.env` file. Open `.env` and paste your key:

```
ANTHROPIC_API_KEY=sk-ant-...
CLAUDE_MODEL=claude-opus-5-5
```

(On macOS or Linux, run `./setup.sh` instead.)

## Run

```powershell
.\run.ps1
```

Then open **http://127.0.0.1:8000** in Chrome. (macOS/Linux: `./run.sh`.)

### First video run

The first time you make a video, the app downloads the Kokoro voice model (~340 MB), the Whisper model (~150 MB) and HyperFrames with its renderer. That happens once; after that, a ~4-minute video takes roughly 10–20 minutes on a typical laptop, most of it rendering frames.

## How it works

```
app/
  server.py        web API + serves the page (FastAPI)
  static/index.html  the page: steps, edits, previews, downloads
  article.py       URL validation and article text extraction
  llm.py           Claude calls that return validated JSON
  summary.py       step 1
  screenplay.py    step 2 (+ edits): Claude writes, code times shots at 140 wpm and checks quotes and numbers
  storyboard.py    step 3 (+ edits): Claude plans panels with a safe drawing kit; code times, renders and checks them
  panels.py, drawkit.py  the drawing kit (writer character, listener dots, cards, rings, icons, text…)
  pdf.py           screenplay and storyboard PDFs (headless Chromium)
  video/
    tts.py         Kokoro voiceover + Whisper word timings
    retime.py      moves every cut onto its spoken word
    compose.py     builds the HyperFrames project (animations, transitions, camera moves)
    audio.py       synthesized music bed (~19.5 dB under the voice) and sound effects
    render.py      runs HyperFrames, loudness-normalizes, adds captions
  rulebooks/       screenplay and storyboard rulebooks
projects/          one folder per article with every output (created on first run)
```

**Checks and flags.** The app flags, rather than hides, anything to look at:
- summary quotes that aren't word for word in the article
- numbers that don't appear in the article
- a voiceover length outside the rulebook range
- drawings the kit doesn't know
- numbers drawn on screen that aren't in the screenplay
- animations cued to words that aren't spoken in that panel

## Test without an API key

```powershell
.\.venv\Scripts\python -m tests.smoke --no-video   # every step except the video
.\.venv\Scripts\python -m tests.smoke              # including a short video render
```

The smoke test stubs Claude's replies with fixtures and runs everything else for real.

## Settings (`.env`)

| Key | Default | |
|---|---|---|
| `ANTHROPIC_API_KEY` | none | required |
| `CLAUDE_MODEL` | `claude-opus-5-5` | any model your key can use, e.g. `claude-sonnet-5-5` for lower cost |
| `PORT` | `8000` | |
| `PROJECTS_DIR` | `./projects` | where outputs are saved |
