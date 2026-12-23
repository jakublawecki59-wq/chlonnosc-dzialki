@echo off
rem ============================================================
rem  Chlonnosc dzialki - uruchomienie na Windows (dwuklik).
rem  1) wybiera Pythona 3.10-3.13, 2) tworzy .venv i instaluje
rem  biblioteki (tylko za pierwszym razem), 3) uruchamia program
rem  i otwiera przegladarke.
rem ============================================================
setlocal EnableDelayedExpansion
chcp 65001 >nul
cd /d "%~dp0"
title Chlonnosc dzialki
echo === Chlonnosc dzialki ===

rem --- 1. wybor Pythona 3.10-3.13 (nowsze sa pomijane):
rem      a) launcher "py" (takze po pelnej sciezce), b) typowe foldery instalacji, c) "python" z PATH
set "PY="
set "WERSJA_OK=import sys; sys.exit(0 if (3,10) <= sys.version_info[:2] <= (3,13) else 1)"
set "LAUNCHER="
for /f "delims=" %%P in ('where py 2^>nul') do if not defined LAUNCHER set "LAUNCHER=%%P"
for %%V in (3.13 3.12 3.11 3.10) do (
  if not defined PY (
    py -%%V -c "import sys" >nul 2>nul && set "PY=py -%%V"
  )
  if not defined PY if defined LAUNCHER (
    "!LAUNCHER!" -%%V -c "import sys" >nul 2>nul && set "PY="!LAUNCHER!" -%%V"
  )
)
for %%N in (313 312 311 310) do (
  for %%K in ("%LOCALAPPDATA%\Programs\Python\Python%%N" "%ProgramFiles%\Python%%N" "C:\Python%%N") do (
    if not defined PY if exist "%%~K\python.exe" (
      "%%~K\python.exe" -c "!WERSJA_OK!" >nul 2>nul && set "PY="%%~K\python.exe""
    )
  )
)
if not defined PY (
  python -c "!WERSJA_OK!" >nul 2>nul && set "PY=python"
)
if not defined PY (
  echo.
  echo [BLAD] Nie znaleziono Pythona w wersji 3.10-3.13.
  echo Zainstaluj Pythona 3.12 z https://www.python.org/downloads/
  echo i zaznacz w instalatorze "Add python.exe to PATH".
  echo Nowsze wersje ^(3.14+^) moga nie miec jeszcze potrzebnych bibliotek.
  pause
  exit /b 1
)
echo Uzywam: !PY!

rem --- 2. srodowisko .venv (odtwarzane, gdy ma zla wersje albo instalacja byla przerwana)
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -c "import sys; sys.exit(0 if (3,10) <= sys.version_info[:2] <= (3,13) else 1)" >nul 2>nul || (
    echo Istniejace srodowisko .venv ma nieobslugiwana wersje Pythona - tworze je od nowa...
    rmdir /s /q .venv
  )
)
if not exist ".venv\Scripts\python.exe" (
  echo Tworze srodowisko .venv ...
  !PY! -m venv .venv
  if errorlevel 1 (
    echo [BLAD] Nie udalo sie utworzyc srodowiska .venv.
    pause
    exit /b 1
  )
)
if not exist ".venv\.zainstalowano" (
  echo Instaluje biblioteki - za pierwszym razem ok. 1-2 minut, potrzebny internet...
  ".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -q --upgrade pip
  ".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt
  if errorlevel 1 (
    echo.
    echo [BLAD] Instalacja bibliotek nie powiodla sie. Sprawdz internet i uruchom start.bat ponownie.
    pause
    exit /b 1
  )
  echo ok> ".venv\.zainstalowano"
)

rem --- 3. start programu (przegladarke otwiera serwer.py)
".venv\Scripts\python.exe" serwer.py %*
echo.
echo Program zostal zatrzymany.
pause
