#!/usr/bin/env bash
# Build the SDK Docker image and export the Chipzen upload tarball.
# Run from Git Bash or WSL on Windows (PowerShell corrupts the gzip pipe).
set -euo pipefail

cd "$(dirname "$0")"

IMAGE="${IMAGE:-pot-odds-07:v1}"
OUT="${OUT:-pot-odds-07.tar.gz}"

docker build -t "$IMAGE" .

# Must not print uid=0; review rejects images that run as root.
docker run --rm --entrypoint id "$IMAGE"

# Expect the compiled .so, requirements.txt and preflop_equity.json; no bot.py.
docker run --rm --entrypoint sh "$IMAGE" -c "ls -l /bot/"

docker save "$IMAGE" | gzip > "$OUT"

ls -lh "$OUT"
echo "Upload $OUT at My Bots -> Add bot -> Upload bot image (name: pot_odds_07)."
