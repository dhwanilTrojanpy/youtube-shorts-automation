#!/bin/bash
# One-time installer. Everything stays inside this folder except:
#   - uv (a small Python manager) in ~/.local/bin, if it is missing
#   - ffmpeg (Homebrew on a Mac, the system package manager on Linux), ONLY if missing and only with FFMPEG_AUTO=1
# Safe to run again: it skips what is already done.
set -euo pipefail
cd "$(dirname "$0")"
ROOT="$(pwd)"
say_step() { printf "\n\033[1m==> %s\033[0m\n" "$1"; }

say_step "1/6 Checking ffmpeg (video encoder)"
if ! command -v ffmpeg >/dev/null; then
  if command -v brew >/dev/null && [ "${FFMPEG_AUTO:-0}" = "1" ]; then
    brew install ffmpeg
  elif command -v brew >/dev/null; then
    echo "ffmpeg is missing. It is a system-wide install: run 'brew install ffmpeg' (or re-run with FFMPEG_AUTO=1 ./setup.sh)."; exit 2
  elif [ "$(uname -s)" = "Linux" ]; then
    if command -v apt-get >/dev/null; then HOW="sudo apt-get update && sudo apt-get install -y ffmpeg"
    elif command -v dnf >/dev/null; then HOW="sudo dnf install -y ffmpeg"
    elif command -v pacman >/dev/null; then HOW="sudo pacman -S --noconfirm ffmpeg"
    else HOW=""; fi
    if [ -n "$HOW" ] && [ "${FFMPEG_AUTO:-0}" = "1" ]; then
      bash -c "$HOW"
    elif [ -n "$HOW" ]; then
      echo "ffmpeg is missing. It is a system-wide install: run '$HOW' (or re-run with FFMPEG_AUTO=1 ./setup.sh)."; exit 2
    else
      echo "ffmpeg is missing. Install it with your system's package manager, then run ./setup.sh again."; exit 2
    fi
  else
    echo "Please install Homebrew (https://brew.sh) and then: brew install ffmpeg"; exit 1
  fi
fi
ffmpeg -version | head -1

say_step "2/6 Checking uv (Python manager, user-level)"
if ! command -v uv >/dev/null && [ ! -x "$HOME/.local/bin/uv" ]; then
  curl -LsSf https://astral.sh/uv/install.sh | sh
fi
UV="$(command -v uv || echo "$HOME/.local/bin/uv")"

say_step "3/6 Creating private Python 3.12 environment in .venv"
[ -x .venv/bin/python ] || "$UV" venv --python 3.12 .venv -q
"$UV" pip install --python .venv/bin/python -q -U \
  yt-dlp pillow numpy requests soundfile kokoro-onnx edge-tts \
  google-api-python-client google-auth-oauthlib google-auth-httplib2 \
  faster-whisper scipy playwright
.venv/bin/python -c "import yt_dlp, kokoro_onnx, PIL, numpy; print('python packages ok, yt-dlp', yt_dlp.version.__version__)"
.venv/bin/python -m playwright install chromium >/dev/null 2>&1 && echo "  page-capture browser ready" \
  || echo "  page-capture browser not installed (tools/capture_page.py will say so); on Linux: sudo .venv/bin/python -m playwright install-deps chromium"

say_step "4/6 Downloading Kokoro voice model (~350 MB, once)"
mkdir -p models
BASE=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
[ -s models/kokoro-v1.0.onnx ] || curl -L --fail -o models/kokoro-v1.0.onnx "$BASE/kokoro-v1.0.onnx"
[ -s models/voices-v1.0.bin ]  || curl -L --fail -o models/voices-v1.0.bin  "$BASE/voices-v1.0.bin"

say_step "4b/6 Installing Chatterbox expressive voice (own environment .venv-tts, ~2 GB with PyTorch)"
if [ ! -x .venv-tts/bin/python ]; then
  "$UV" venv --python 3.11 .venv-tts -q
fi
"$UV" pip install --python .venv-tts/bin/python -q chatterbox-tts "setuptools<81" \
  && echo "  Chatterbox ready (Kokoro stays as the fast fallback)" \
  || echo "  Chatterbox could not be installed; videos will use Kokoro voices."

say_step "5/6 Creating folders and private settings file"
mkdir -p research/topics research/reach research/cycle projects assets/music assets/voices secrets .cache data
chmod 700 secrets
[ -f .env ] || cp config/env.example .env
chmod 600 .env
grep -q "^secrets/" .gitignore 2>/dev/null || printf ".venv/\nmodels/\nsecrets/\n.env\n.cache/\nprojects/*/work/\nremotion/node_modules/\nremotion/public/jobs/\n" >> .gitignore

say_step "5b/6 Installing Remotion (the fold and room engines; free for individuals)"
if command -v node >/dev/null && command -v npm >/dev/null; then
  (cd remotion && npm install --no-audit --no-fund --silent) && echo "  Remotion installed in remotion/node_modules"
else
  echo "  Node.js is missing. The picture engines need it: install Node.js 20 or newer (system-wide: 'brew install node' on a Mac, or your Linux package manager) and re-run."
fi

say_step "6/6 Installing the skills and the swarm seats into Claude Code"
mkdir -p .claude/skills .claude/agents
for d in skills/*/; do
  name="$(basename "$d")"
  rm -rf ".claude/skills/$name"; cp -R "$d" ".claude/skills/$name"
  echo "  installed skill: /$name"
done
for f in agents/*.md; do
  cp "$f" ".claude/agents/$(basename "$f")"
done
echo "  installed $(ls .claude/agents | wc -l | tr -d ' ') swarm seats (python pipeline.py swarm list)"

.venv/bin/python pipeline.py doctor || true
echo
echo "Next: python pipeline.py list"
