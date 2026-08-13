@echo off
REM Start the application on Windows.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Virtual environment not found. Run: setup.bat
  exit /b 1
)
.venv\Scripts\python run.py
