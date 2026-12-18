@echo off
rem Double-click this file to run the Screenshot Tool on Windows.
rem The first time, it sets itself up (a few minutes). After that it starts right away.
setlocal
cd /d "%~dp0"
title Screenshot Tool
echo ==============================================
echo                Screenshot Tool
echo ==============================================
echo.

rem 1. Find Python (the "py" launcher first; plain "python" can be a Microsoft Store shortcut).
set "PY="
py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>&1 && set "PY=py -3"
if not defined PY (
  python -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>&1 && set "PY=python"
)
if not defined PY if exist "%LOCALAPPDATA%\Programs\Python\Launcher\py.exe" set PY="%LOCALAPPDATA%\Programs\Python\Launcher\py.exe" -3

if not defined PY (
  echo Python isn't installed yet.
  where winget >nul 2>&1
  if not errorlevel 1 (
    echo Installing Python for you now. If Windows asks for permission, click Yes.
    winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
    echo.
    echo Python is installed. Close this window and double-click "Start Screenshot Tool ^(Windows^)" again.
  ) else (
    echo Opening the Python download page...
    echo   1. Click the yellow "Download Python" button and open the file.
    echo   2. IMPORTANT: tick the box "Add python.exe to PATH" at the bottom of the installer.
    echo   3. Click "Install Now". When it finishes, double-click this launcher again.
    start "" "https://www.python.org/downloads/windows/"
  )
  echo.
  pause
  exit /b 0
)
echo Using Python: %PY%

rem 2. One-time setup: a private copy of Python's add-ons, kept in the .venv folder.
if not exist ".venv\installed-v1" (
  echo.
  echo First-time setup: installing what the tool needs. This takes a few minutes...
  if exist ".venv" rmdir /s /q ".venv"
  %PY% -m venv .venv || goto :setupfail
  ".venv\Scripts\python.exe" -m pip install --quiet --upgrade pip
  ".venv\Scripts\python.exe" -m pip install --quiet -r requirements.txt || goto :setupfail
  echo done> ".venv\installed-v1"
  echo Setup complete.
)

rem 3. Run the tool with pop-up windows.
echo.
".venv\Scripts\python.exe" shoot.py --gui
echo.
echo You can close this window.
pause
exit /b 0

:setupfail
echo.
echo Setup didn't finish. Check your internet connection and double-click the launcher again.
if exist ".venv" rmdir /s /q ".venv"
pause
exit /b 1
