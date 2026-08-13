"""Application configuration.

Configuration values are loaded from environment variables and a local
``.env`` file (if present). Defaults are development friendly.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Base directory of the project (the folder containing this file).
BASE_DIR = Path(__file__).resolve().parent

# Load variables from the .env file into the environment (does not
# override variables that are already set in the environment).
load_dotenv(BASE_DIR / ".env")


def _env_int(name, default):
    """Read an integer environment variable, falling back to default."""
    raw = os.environ.get(name)
    if raw is None or str(raw).strip() == "":
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def _env_float(name, default):
    """Read a float environment variable, falling back to default."""
    raw = os.environ.get(name)
    if raw is None or str(raw).strip() == "":
        return default
    try:
        return float(raw)
    except ValueError:
        return default


def _env_bool(name, default):
    """Read a boolean environment variable, falling back to default."""
    raw = os.environ.get(name)
    if raw is None or str(raw).strip() == "":
        return default
    return str(raw).strip().lower() in ("1", "true", "yes", "on")


class Config:
    """Central configuration object for the application."""

    # ------------------------------------------------------------------
    # Flask / application
    # ------------------------------------------------------------------
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")
    DEBUG = _env_bool("FLASK_DEBUG", False)
    HOST = os.environ.get("FLASK_HOST", "127.0.0.1")
    PORT = _env_int("FLASK_PORT", 5000)

    # ------------------------------------------------------------------
    # Database
    # ------------------------------------------------------------------
    DATABASE_DIR = BASE_DIR / "database"
    DATABASE_PATH = DATABASE_DIR / os.environ.get("DATABASE_NAME", "system_monitoring.db")
    SQLALCHEMY_DATABASE_URI = f"sqlite:///{DATABASE_PATH}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        # SQLite connections are used from the monitoring thread as well as
        # Flask request threads, so disable the per-thread check.
        "connect_args": {"check_same_thread": False},
        "pool_pre_ping": True,
    }

    # ------------------------------------------------------------------
    # Logging
    # ------------------------------------------------------------------
    LOGS_DIR = BASE_DIR / "logs"
    LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"

    # ------------------------------------------------------------------
    # Monitoring
    # ------------------------------------------------------------------
    MONITORING_ENABLED = _env_bool("MONITORING_ENABLED", True)
    MONITORING_INTERVAL = _env_int("MONITORING_INTERVAL", 5)  # seconds
    MAX_METRICS_HISTORY = _env_int("MAX_METRICS_HISTORY", 10000)
    MAX_LOG_HISTORY = _env_int("MAX_LOG_HISTORY", 20000)

    # ------------------------------------------------------------------
    # Alert thresholds
    # ------------------------------------------------------------------
    CPU_WARNING_THRESHOLD = _env_float("CPU_WARNING_THRESHOLD", 80)
    RAM_WARNING_THRESHOLD = _env_float("RAM_WARNING_THRESHOLD", 80)
    DISK_WARNING_THRESHOLD = _env_float("DISK_WARNING_THRESHOLD", 90)
    # Seconds to wait before creating another alert for the same metric.
    ALERT_COOLDOWN = _env_int("ALERT_COOLDOWN", 300)

    # ------------------------------------------------------------------
    # First admin account (used only when the user table is empty)
    # ------------------------------------------------------------------
    ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")

    # ------------------------------------------------------------------
    # Health score
    # ------------------------------------------------------------------
    HEALTH_EXCELLENT_MIN = _env_float("HEALTH_EXCELLENT_MIN", 90)
    HEALTH_GOOD_MIN = _env_float("HEALTH_GOOD_MIN", 75)
    HEALTH_WARNING_MIN = _env_float("HEALTH_WARNING_MIN", 50)


def get_config():
    """Return the configuration class (kept for readability/future use)."""
    return Config
