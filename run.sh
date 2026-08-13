#!/usr/bin/env bash
# Start the application on Linux / macOS.
cd "$(dirname "$0")"
if [ ! -f ".venv/bin/python" ]; then
  echo "Virtual environment not found. Run: bash setup.sh"
  exit 1
fi
exec .venv/bin/python run.py
