"""Log-file viewing routes.

The main logs page shows database-backed log entries (via /api/logs).
These endpoints expose the raw log *files* for debugging purposes.
"""

from pathlib import Path

from flask import Blueprint, current_app, jsonify, render_template

from app.routes.auth import login_required

logs_bp = Blueprint("logs", __name__)

LOG_FILE_NAMES = ("application.log", "monitoring.log", "error.log")


def read_log_tail(log_file, max_lines=50):
    """Return the last ``max_lines`` lines of a file (read-only, safe)."""
    path = Path(log_file)
    if not path.exists():
        return []
    lines = []
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            # Walk the file with a sliding window to keep memory bounded.
            from collections import deque

            queue = deque(maxlen=max_lines)
            for line in handle:
                queue.append(line.rstrip("\n"))
            lines = list(queue)
    except OSError:
        lines = []
    return lines


@logs_bp.route("/api/log-files")
@login_required
def api_log_files():
    """Return the tail of each log file as JSON."""
    logs_dir = Path(current_app.config["LOGS_DIR"])
    result = {}
    for name in LOG_FILE_NAMES:
        result[name] = read_log_tail(logs_dir / name)
    return jsonify(result)


@logs_bp.route("/logs/files")
@login_required
def view_log_files():
    """HTML page that renders the raw log files."""
    return render_template("log_files.html")
