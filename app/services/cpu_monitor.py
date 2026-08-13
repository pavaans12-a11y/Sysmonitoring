"""CPU monitoring service.

Collects real CPU information using psutil:
usage percentage, physical/logical core counts, frequency and per-core usage.
"""

import platform
import time

import psutil

from app.services.helpers import safe_float, safe_percent

# Used so ``cpu_percent`` is measured over a small interval the first time.
_PRIME_TIME = 0.5


def get_cpu_info():
    """Return a dictionary describing the current CPU state.

    Fields:
        usage           - overall CPU usage percentage (0-100)
        cores           - physical core count
        logical_cores   - logical core (thread) count
        frequency       - current frequency in MHz (0 when unsupported)
        max_frequency   - maximum frequency in MHz (0 when unsupported)
        per_core        - list of per-core usage percentages
        architecture    - machine architecture string
        model           - processor name (from platform module)
    """
    info = {
        "usage": 0.0,
        "cores": 0,
        "logical_cores": 0,
        "frequency": 0,
        "max_frequency": 0,
        "per_core": [],
        "architecture": platform.machine(),
        "model": "",
    }

    try:
        info["usage"] = safe_percent(psutil.cpu_percent(interval=None))
    except Exception:
        pass

    try:
        info["logical_cores"] = psutil.cpu_count(logical=True) or 0
    except Exception:
        info["logical_cores"] = 0
    try:
        info["cores"] = psutil.cpu_count(logical=False) or info["logical_cores"]
    except Exception:
        info["cores"] = info["logical_cores"]

    try:
        freq = psutil.cpu_freq()
        if freq is not None:
            info["frequency"] = int(safe_float(getattr(freq, "current", 0)))
            info["max_frequency"] = int(safe_float(getattr(freq, "max", 0)))
    except Exception:
        pass

    try:
        per_core = psutil.cpu_percent(interval=None, percpu=True)
        info["per_core"] = [safe_percent(v) for v in per_core]
    except Exception:
        info["per_core"] = []

    try:
        info["model"] = platform.processor() or ""
    except Exception:
        info["model"] = ""

    return info


def measure_usage(interval=_PRIME_TIME):
    """Measure CPU usage over a short real interval.

    Useful for the dashboard/API so the first value is not 0.0.
    """
    try:
        # Prime the counters first so the interval measurement is accurate.
        psutil.cpu_percent(interval=None)
        time.sleep(interval)
        return safe_percent(psutil.cpu_percent(interval=None))
    except Exception:
        return 0.0
