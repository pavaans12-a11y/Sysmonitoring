# System Monitoring Dashboard

A Flask-based web dashboard for real-time system monitoring — tracks CPU, RAM, disk, and network usage with live charts, configurable alerts, and a health score.

A self-hosted, Flask-based system monitoring dashboard that tracks real-time CPU, RAM, disk, and network usage. It collects metrics on a configurable interval in a background thread, stores history in SQLite, and surfaces everything through an authenticated web UI with live charts, threshold-based alerts, and an overall system health score.

## Features

- **Live monitoring** — CPU (per-core usage, frequency, load), RAM, disk, and network throughput collected via `psutil` in a background thread that never blocks the web app.
- **Interactive dashboard** — KPI cards with gauges, historical trend charts (Chart.js, vendored, no CDN), and auto-refresh.
- **Alerts** — configurable CPU/RAM/disk thresholds with warning/critical severity, per-metric cooldown, and acknowledgment workflow.
- **Health score** — 0–100 score with status rating (Excellent / Good / Warning / Critical) based on current usage vs. thresholds.
- **Process monitoring** — sortable/searchable live process table with top-50 process snapshots saved for history.
- **System info page** — OS, CPU, memory, and network details.
- **Logging** — file-based logs plus a browsable log viewer with level filtering; errors mirrored into the database.
- **Settings page** — change thresholds and monitoring interval at runtime (persisted in the database).
- **Authentication** — admin login with hashed passwords; a first admin account is bootstrapped automatically.
- **JSON API** — all data available via authenticated `/api/` endpoints (handy for scripts or external dashboards).
- **Database hygiene** — automatic pruning of old metric/log/alert/process-snapshot rows.

## Tech stack

- Python 3 / Flask 3 · Flask-SQLAlchemy 3 · SQLite (WAL mode) · psutil 6 · Chart.js · pytest (test suite included)

## Quick start

```
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                # then edit values
python run.py
```

Visit `http://127.0.0.1:5000` and log in with the default `admin` / `admin123` (change it before production!). Setup scripts (`setup.sh`/`setup.bat`) and `run.sh`/`run.bat` are included.
