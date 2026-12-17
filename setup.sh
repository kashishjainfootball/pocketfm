#!/usr/bin/env bash
# One-time setup on macOS/Linux:  ./setup.sh
set -e
for c in python3 node ffmpeg; do command -v $c >/dev/null || { echo "Missing: $c"; exit 1; }; done
[ -d .venv ] || python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m playwright install chromium
[ -f .env ] || { cp .env.example .env; echo "Created .env. Paste your ANTHROPIC_API_KEY into it."; }
echo "Setup done. Start the app with: ./run.sh"
