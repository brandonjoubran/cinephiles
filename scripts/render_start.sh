#!/usr/bin/env bash
# Render start: materialize Google creds from env, then run one Uvicorn worker.
set -euo pipefail

if [[ -n "${GOOGLE_CREDS_JSON:-}" ]]; then
  CREDS_PATH="${GOOGLE_CREDS_FILE:-/tmp/google-creds.json}"
  printf '%s' "$GOOGLE_CREDS_JSON" > "$CREDS_PATH"
  export GOOGLE_CREDS_FILE="$CREDS_PATH"
fi

# One worker only — the sheet cache is a local JSON file.
exec uvicorn main:app --host 0.0.0.0 --port "${PORT:-8000}" --workers 1
