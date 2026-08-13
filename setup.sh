#!/usr/bin/env bash
# ----------------------------------------------------------------------------
# One-time setup script for Linux / macOS.
#
#   - creates a Python virtual environment (.venv)
#   - installs the dependencies from requirements.txt
#   - creates the required folders
#   - initialises the SQLite database
#
# Run:  bash setup.sh
# Then: bash run.sh   (or)   .venv/bin/python run.py
# ----------------------------------------------------------------------------
set -e

cd "$(dirname "$0")"

echo "==> Creating virtual environment (.venv)..."
if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi

echo "==> Activating virtual environment and upgrading pip..."
# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install --upgrade pip

echo "==> Installing dependencies..."
pip install -r requirements.txt

echo "==> Creating required folders..."
mkdir -p database logs

echo "==> Initialising the database..."
if [ ! -f ".env" ]; then
  echo "    No .env file found - creating one from .env.example (default settings)."
  cp .env.example .env
fi
python -c "from app import create_app; create_app(); print('    Database initialised.')"

echo ""
echo "Setup complete."
echo ""
echo "Start the application with:"
echo "    bash run.sh"
echo ""
echo "Open http://127.0.0.1:5000 in your browser and log in."
echo "Default admin login: admin / admin123 (change it in .env before production)."
