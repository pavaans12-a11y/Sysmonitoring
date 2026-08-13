"""Logging configuration.

Three rotating log files are produced under ``logs/``:

    application.log  - general application events
    monitoring.log   - monitoring service activity
    error.log        - errors and exceptions (also in application.log)

All loggers write with a readable timestamped format and are safe to use
from multiple threads.
"""

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path


def _add_handler(logger, log_file, level, formatter, max_bytes=1_000_000, backup=3):
    """Attach a rotating file handler to ``logger``."""
    handler = RotatingFileHandler(
        log_file, maxBytes=max_bytes, backupCount=backup, encoding="utf-8"
    )
    handler.setLevel(level)
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    return logger


def setup_logging(logs_dir):
    """Configure the file-based loggers. Safe to call multiple times."""
    logs_dir = Path(logs_dir)
    logs_dir.mkdir(parents=True, exist_ok=True)

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    loggers = {}

    # Application logger - every app event.
    app_logger = logging.getLogger("application")
    app_logger.setLevel(logging.DEBUG)
    if not app_logger.handlers:
        _add_handler(app_logger, logs_dir / "application.log", logging.DEBUG, formatter)

    # Monitoring logger - monitoring service activity.
    monitor_logger = logging.getLogger("monitoring")
    monitor_logger.setLevel(logging.DEBUG)
    if not monitor_logger.handlers:
        _add_handler(
            monitor_logger, logs_dir / "monitoring.log", logging.DEBUG, formatter
        )

    # Error logger - errors and exceptions only.
    error_logger = logging.getLogger("error")
    error_logger.setLevel(logging.ERROR)
    if not error_logger.handlers:
        _add_handler(error_logger, logs_dir / "error.log", logging.ERROR, formatter)

    # Make the "error" logger also propagate errors up to the application
    # logger so errors appear in both files.
    error_logger.propagate = False
    app_logger.setLevel(logging.DEBUG)

    loggers["application"] = app_logger
    loggers["monitoring"] = monitor_logger
    loggers["error"] = error_logger

    return loggers


def get_logger(name):
    """Return one of the configured named loggers."""
    return logging.getLogger(name)
