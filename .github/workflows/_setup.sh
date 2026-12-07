#!/usr/bin/env bash
# shared runner setup (ubuntu-latest): current static ffmpeg (same major as the laptop), fonts, python deps, hyperframes
set -e
sudo apt-get update -qq
sudo apt-get install -y -qq fonts-noto-core fonts-noto-color-emoji xz-utils >/dev/null
curl -sL -o /tmp/ff.tar.xz https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-linux64-gpl.tar.xz
mkdir -p /tmp/ff && tar -xf /tmp/ff.tar.xz -C /tmp/ff --strip-components=1
sudo cp /tmp/ff/bin/ffmpeg /tmp/ff/bin/ffprobe /usr/local/bin/
ffmpeg -version | head -1
pip install -q -r requirements.txt
npm i -g hyperframes@0.10.17 >/dev/null 2>&1 || true
echo "CHROME_PATH=$(which google-chrome || which chromium)" >> "$GITHUB_ENV"
