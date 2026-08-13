"""System information service.

Collects general host information: hostname, OS, version, architecture,
processor, Python version, boot time and uptime.
"""

import platform
import sys
from datetime import datetime, timezone

import psutil

from app.services.helpers import seconds_to_uptime


def get_system_info():
    """Return general system information as a dictionary."""
    boot_ts = None
    try:
        boot_ts = psutil.boot_time()
    except Exception:
        boot_ts = None

    boot_dt = None
    uptime_seconds = 0
    if boot_ts:
        boot_dt = datetime.fromtimestamp(boot_ts, tz=timezone.utc)
        uptime_seconds = max(
            int((datetime.now(timezone.utc) - boot_dt).total_seconds()), 0
        )

    return {
        "hostname": _safe(lambda: platform.node()),
        "system": _safe(lambda: platform.system()),
        "os_version": _safe(lambda: platform.version()),
        "release": _safe(lambda: platform.release()),
        "architecture": _safe(lambda: platform.machine()),
        "processor": _safe(lambda: platform.processor()),
        "python_version": sys.version.split()[0],
        "python_implementation": platform.python_implementation(),
        "boot_time": boot_dt.isoformat() if boot_dt else None,
        "uptime_seconds": uptime_seconds,
        "uptime": seconds_to_uptime(uptime_seconds),
        "cpu_count": _safe(lambda: psutil.cpu_count(logical=True) or 0),
    }


def _safe(func, default=""):
    """Call func() returning ``default`` if it raises an exception."""
    try:
        return func()
    except Exception:
        return default
