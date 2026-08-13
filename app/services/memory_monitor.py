"""Memory (RAM) monitoring service."""

import psutil

from app.services.helpers import bytes_to_human, safe_float, safe_percent


def get_memory_info():
    """Return the current RAM state as a dictionary.

    Byte values are given both as raw numbers and human readable strings.
    """
    info = {
        "total": 0,
        "used": 0,
        "available": 0,
        "free": 0,
        "percent": 0.0,
        "total_h": "0 B",
        "used_h": "0 B",
        "available_h": "0 B",
        "free_h": "0 B",
    }

    try:
        vm = psutil.virtual_memory()
    except Exception:
        return info

    info["total"] = int(safe_float(getattr(vm, "total", 0)))
    info["used"] = int(safe_float(getattr(vm, "used", 0)))
    info["available"] = int(safe_float(getattr(vm, "available", 0)))
    # 'free' is not present on every platform, so fall back to available.
    info["free"] = int(safe_float(getattr(vm, "free", vm.available)))
    info["percent"] = safe_percent(getattr(vm, "percent", 0))

    info["total_h"] = bytes_to_human(info["total"])
    info["used_h"] = bytes_to_human(info["used"])
    info["available_h"] = bytes_to_human(info["available"])
    info["free_h"] = bytes_to_human(info["free"])

    return info


def get_swap_info():
    """Return swap memory usage (useful on Linux, may be empty on Windows)."""
    info = {"total": 0, "used": 0, "percent": 0.0, "total_h": "0 B", "used_h": "0 B"}
    try:
        swap = psutil.swap_memory()
    except Exception:
        return info
    info["total"] = int(safe_float(getattr(swap, "total", 0)))
    info["used"] = int(safe_float(getattr(swap, "used", 0)))
    info["percent"] = safe_percent(getattr(swap, "percent", 0))
    info["total_h"] = bytes_to_human(info["total"])
    info["used_h"] = bytes_to_human(info["used"])
    return info
