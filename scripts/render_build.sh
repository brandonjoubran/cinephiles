#!/usr/bin/env bash
# Render build: Python deps + Vite production bundle (same-origin API).
set -euo pipefail

pip install -r requirements.txt

cd frontend
npm ci
# Empty base URL → browser calls the same host that serves the SPA.
VITE_API_URL= npm run build
cd ..
