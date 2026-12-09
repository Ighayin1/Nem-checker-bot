@echo off
setlocal
cd /d "%~dp0"
title NEM Checker Bot

echo ============================================
echo              NEM Checker Bot
echo ============================================
echo.

rem ---------- 1. Settings file ----------
if exist "config.ini" goto :have_config
if exist "config.example.ini" copy "config.example.ini" "config.ini" >nul
echo First time setup:
echo Fill in your username, password and batch in the Notepad window,
echo save it, close Notepad, then double-click run_bot again.
start "" notepad "config.ini"
pause
exit /b
:have_config

if not exist "Input" mkdir "Input"
if not exist "Output" mkdir "Output"

rem ---------- 2. Find Python, or install it ----------
set "PY="
for /f "delims=" %%i in ('py -3 -c "import sys;print(sys.executable)" 2^>nul') do set "PY=%%i"
if not defined PY for /f "delims=" %%i in ('python -c "import sys;print(sys.executable)" 2^>nul') do set "PY=%%i"
if defined PY if not exist "%PY%" set "PY="
if defined PY goto :have_python

if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" (
    set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
    goto :have_python
)

where winget >nul 2>&1 || goto :no_python
echo Python is not installed. Installing it now, this can take a few minutes...
winget install -e --id Python.Python.3.12 --scope user --silent --accept-package-agreements --accept-source-agreements
set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not exist "%PY%" goto :no_python

:have_python

rem ---------- 3. Private Python environment for the bot ----------
set "VPY=.venv\Scripts\python.exe"
if exist "%VPY%" goto :have_venv
echo Setting up the bot for first use...
"%PY%" -m venv .venv || goto :error
:have_venv

rem ---------- 4. Libraries - only installed when needed ----------
fc /b "requirements.txt" ".venv\requirements.installed" >nul 2>&1
if not errorlevel 1 goto :libs_ok
echo Installing required libraries, this only happens the first time...
"%VPY%" -m pip install --upgrade pip --quiet
"%VPY%" -m pip install -r requirements.txt || goto :error
"%VPY%" -m playwright install chromium || goto :error
copy /y "requirements.txt" ".venv\requirements.installed" >nul
:libs_ok

rem ---------- 5. Check there is a CSV to read ----------
if exist "Input\*.csv" goto :have_csv
echo.
echo No CSV file found in the Input folder.
echo Put your CSV in the Input folder that just opened,
echo then double-click run_bot again.
start "" explorer "Input"
pause
exit /b
:have_csv

rem ---------- 6. Run the bot ----------
echo.
echo Running the bot...
echo.
"%VPY%" Nem-bot.py
if errorlevel 1 goto :error

echo.
echo ============================================
echo   Finished. Opening the Output folder...
echo ============================================
start "" explorer "Output"
pause
exit /b 0

:no_python
echo.
echo Python could not be installed automatically.
echo The Python download page will open. Install it, and on the first
echo screen tick "Add python.exe to PATH". Then double-click run_bot again.
start "" "https://www.python.org/downloads/"
pause
exit /b 1

:error
echo.
echo ============================================
echo   Something went wrong.
echo   Take a screenshot of this window and send it
echo   to whoever set up the bot.
echo ============================================
pause
exit /b 1
