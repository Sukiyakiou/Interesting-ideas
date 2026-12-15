@echo off
rem GGGA pet player - pure ASCII launcher (keeps cmd parsing safe on Chinese Windows)
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
  echo [ERROR] .venv\Scripts\pythonw.exe not found.
  echo Please reinstall the environment or run from the project folder.
  pause
  exit /b 1
)
start "" ".venv\Scripts\pythonw.exe" "%~dp0pet_app.py"
