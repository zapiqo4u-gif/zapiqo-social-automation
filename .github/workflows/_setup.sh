#!/usr/bin/env bash
# shared runner setup (ubuntu-latest): ffmpeg, fonts, python deps, hyperframes
set -e
sudo apt-get update -qq
sudo apt-get install -y -qq ffmpeg fonts-noto-core fonts-noto-color-emoji >/dev/null
pip install -q -r requirements.txt
npm i -g hyperframes@0.10.17 >/dev/null 2>&1 || true
echo "CHROME_PATH=$(which google-chrome || which chromium)" >> "$GITHUB_ENV"
