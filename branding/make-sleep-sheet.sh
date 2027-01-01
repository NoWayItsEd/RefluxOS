#!/bin/bash
# Turns the one-second sleep clip into the frame sheet that sleepanim.py plays.
cd "$(dirname "$0")/.."
ffmpeg -y -loglevel error -i system_files/usr/share/refluxos/animations/sleep.webm \
    -vf "fps=30,tile=6x5" -frames:v 1 -q:v 3 \
    system_files/usr/share/refluxos/animations/sleep-sheet.jpg
