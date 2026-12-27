@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  python -m venv .venv
  if errorlevel 1 goto fail
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
if not exist .env copy .env.example .env >nul
".venv\Scripts\python.exe" -m scripts.start_demo
goto end
:fail
echo Please install Python 3.11 or 3.12 and check your internet connection.
pause
:end

