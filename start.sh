#!/usr/bin/env bash
# Chłonność działki – uruchomienie na macOS / Linux:  ./start.sh
# Wybiera Pythona 3.10–3.13, tworzy .venv, instaluje biblioteki (tylko raz) i otwiera przeglądarkę.
set -e
cd "$(dirname "$0")"
echo "=== Chłonność działki ==="

PY=""
for kandydat in python3.13 python3.12 python3.11 python3.10 python3 python; do
  if command -v "$kandydat" >/dev/null 2>&1 && \
     "$kandydat" -c 'import sys; sys.exit(0 if (3,10) <= sys.version_info[:2] <= (3,13) else 1)' 2>/dev/null; then
    PY="$kandydat"; break
  fi
done
if [ -z "$PY" ]; then
  echo "[BŁĄD] Nie znaleziono Pythona 3.10–3.13. Zainstaluj go z https://www.python.org/downloads/"
  echo "       (macOS: brew install python@3.12, Ubuntu: sudo apt install python3.12-venv)."
  exit 1
fi
echo "Używam: $PY"

if [ -x .venv/bin/python ] && ! .venv/bin/python -c 'import sys; sys.exit(0 if (3,10) <= sys.version_info[:2] <= (3,13) else 1)' 2>/dev/null; then
  echo "Środowisko .venv ma nieobsługiwaną wersję Pythona – tworzę je od nowa…"
  rm -rf .venv
fi
if [ ! -x .venv/bin/python ]; then
  echo "Tworzę środowisko .venv …"
  "$PY" -m venv .venv || { echo "[BŁĄD] Nie udało się utworzyć .venv (Ubuntu: sudo apt install python3-venv)."; exit 1; }
fi
if [ ! -f .venv/.zainstalowano ]; then
  echo "Instaluję biblioteki – za pierwszym razem ok. 1–2 minut, potrzebny internet…"
  .venv/bin/python -m pip install --disable-pip-version-check -q --upgrade pip
  .venv/bin/python -m pip install --disable-pip-version-check -r requirements.txt || {
    echo "[BŁĄD] Instalacja bibliotek nie powiodła się. Sprawdź internet i uruchom ./start.sh ponownie."; exit 1; }
  echo ok > .venv/.zainstalowano
fi
exec .venv/bin/python serwer.py "$@"
