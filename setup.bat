@echo off
REM ---------------------------------------------------------------------------
REM One-time setup script for Windows.
REM
REM   - creates a Python virtual environment (.venv)
REM   - installs the dependencies from requirements.txt
REM   - creates the required folders
REM   - initialises the SQLite database
REM
REM Run:  setup.bat
REM Then: run.bat  (or)  .venv\Scripts\python run.py
REM ---------------------------------------------------------------------------
@echo off
setlocal

cd /d "%~dp0"

if not exist ".venv" (
  echo ==^> Creating virtual environment (.venv)...
  python -m venv .venv
)

echo ==^> Installing dependencies...
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt

echo ==^> Creating required folders...
if not exist "database" mkdir database
if not exist "logs" mkdir logs

echo ==^> Initialising the database...
if not exist ".env" (
  echo     No .env file found - creating one from .env.example (default settings).
  copy .env.example .env >nul
)
python -c "from app import create_app; create_app(); print('    Database initialised.')"

echo.
echo Setup complete.
echo.
echo Start the application with:  run.bat
echo Open http://127.0.0.1:5000 in your browser and log in.
echo Default admin login: admin / admin123 ^(change it in .env before production^).
