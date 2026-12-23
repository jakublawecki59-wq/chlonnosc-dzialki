#!/usr/bin/env bash
# Chłonność działki – uruchomienie na macOS / Linux
set -e
cd "$(dirname "$0")"
if [ ! -d .venv ]; then
  echo "Tworzę środowisko .venv ..."
  python3 -m venv .venv
  .venv/bin/python -m pip install --upgrade pip >/dev/null
  .venv/bin/python -m pip install -r requirements.txt
fi
exec .venv/bin/python serwer.py "$@"
