#!/usr/bin/env bash
# One command for a Mac or Linux machine: sets everything up the first time, then starts SPANDA AI.
set -euo pipefail
cd "$(dirname "$0")/backend"
if [ -f ../.env ]; then set -a; . ../.env; set +a; fi
PY=""
for p in python3.13 python3.12 python3.11 python3; do
  if command -v "$p" >/dev/null && "$p" -c 'import sys; sys.exit(sys.version_info < (3, 11))'; then PY=$p; break; fi
done
[ -n "$PY" ] || { echo "Python 3.11 or newer is needed. On a Mac: brew install python@3.12"; exit 1; }
[ -d .venv ] || "$PY" -m venv .venv
.venv/bin/pip install -q --disable-pip-version-check -r requirements.txt
.venv/bin/python scripts/download_models.py
[ -f storage/spanda.db ] || .venv/bin/python scripts/seed_demo.py
echo "SPANDA AI is starting at http://localhost:${PORT:-8000}"
exec .venv/bin/python -m uvicorn app.main:app --port "${PORT:-8000}"
