@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo === Chlonnosc dzialki ===
where py >nul 2>nul && (set PY=py -3) || (set PY=python)
if not exist .venv (
  echo Tworze srodowisko .venv ...
  %PY% -m venv .venv || (echo Nie znaleziono Pythona. Zainstaluj go z python.org i zaznacz "Add python.exe to PATH". & pause & exit /b 1)
  .venv\Scripts\python -m pip install --upgrade pip >nul
  .venv\Scripts\python -m pip install -r requirements.txt || (echo Instalacja bibliotek nie powiodla sie - sprawdz internet. & pause & exit /b 1)
)
.venv\Scripts\python serwer.py %*
pause
