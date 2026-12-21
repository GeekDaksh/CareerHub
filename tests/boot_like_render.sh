#!/usr/bin/env bash
# Start the web app with ONLY the packages Render installs (app/requirements.txt), using render.yaml's start command.
# Dec 2026: five deploys failed because a new import needed a package that only the collectors install.
set -eu
cd "$(dirname "$0")/.."
V=$(mktemp -d); D=$(mktemp -d)
python -m venv "$V"; "$V/bin/pip" install -q -r app/requirements.txt
export PATH="$V/bin:$PATH" PORT=8791 RENDER=true APP_PASSWORD=boot-test-password SESSION_SECRET=boot-test-secret-boot-test-secret-boot DATA_DIR="$D"
unset HF_TOKEN || true
bash -c "$(sed -n 's/^ *startCommand: //p' render.yaml)" > "$V/log" 2>&1 &
P=$!
for i in $(seq 1 30); do
  if curl -fs "http://127.0.0.1:$PORT/healthz" > /dev/null; then echo "PASS the app starts with Render's packages only"; pkill -P $P 2>/dev/null || true; kill $P 2>/dev/null || true; exit 0; fi
  sleep 1
done
echo "FAIL the app does not start with Render's packages:"; tail -15 "$V/log"; kill $P 2>/dev/null || true; exit 1
