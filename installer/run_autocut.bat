@echo off
set ROOT=%~dp0..
cd /d "%ROOT%"
if not exist .venv\Scripts\python.exe (
  echo Environment not found. Run installer\install_windows.ps1 first.
  pause
  exit /b 1
)
.venv\Scripts\python.exe -m app.gui
if errorlevel 1 pause
