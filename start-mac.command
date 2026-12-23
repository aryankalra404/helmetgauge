#!/bin/bash
# Double-click to open HelmetGauge. The first time it sets itself up. Works on Mac and Linux.
cd "$(dirname "$0")" || exit 1
home="$HOME/.helmetgauge"; mkdir -p "$home"
export PATH="$HOME/.local/bin:$PATH" UV_PROJECT_ENVIRONMENT="$home/env"
if ! command -v uv >/dev/null; then
  echo "HelmetGauge needs a free tool called uv (docs.astral.sh/uv)."
  read -r -p "Install it now? [y/n] " a
  [ "$a" = y ] || exit 1
  curl -LsSf https://astral.sh/uv/install.sh | sh || exit 1
fi
if [ ! -f "$home/camera" ]; then
  echo "Reading your own pictures and video needs the camera part: about 3 GB to download, once."
  read -r -p "Get it now? n = only look around, with the example. [y/n] " a
  [ "$a" = y ] && touch "$home/camera"
fi
extra=""; [ -f "$home/camera" ] && extra="--extra vision"
echo "Starting. Keep this window open while you use HelmetGauge."
uv run --no-dev $extra helmetgauge demo "$@" || read -r -p "Something went wrong. Press Enter to close. " _
