"""Small shared helpers used by the monitoring services."""

import psutil


def bytes_to_human(size, suffix="B"):
    """Convert a byte count into a human readable string (KB, MB, GB...).

    Examples:
        bytes_to_human(1536)      -> "1.50 KB"
        bytes_to_human(2_147_483_648) -> "2.00 GB"
    """
    size = max(0, int(size))
    value = float(size)
    for unit in ("", "K", "M", "G", "T", "P"):
        if value < 1024.0 or unit == "P":
            if unit == "":
                return f"{int(value)} {suffix}"
            return f"{value:.2f} {unit}{suffix}"
        value /= 1024.0
    return f"{value:.2f} P{suffix}"


def seconds_to_uptime(seconds):
    """Convert seconds into a readable uptime string (days, hours, minutes)."""
    seconds = max(0, int(seconds))
    days, rem = divmod(seconds, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, secs = divmod(rem, 60)
    parts = []
    if days:
        parts.append(f"{days}d")
    if hours:
        parts.append(f"{hours}h")
    if minutes:
        parts.append(f"{minutes}m")
    if secs or not parts:
        parts.append(f"{secs}s")
    return " ".join(parts)


def safe_float(value, default=0.0):
    """Return a rounded float or ``default`` if the value is unusable."""
    try:
        value = float(value)
    except (TypeError, ValueError):
        return default
    if value != value or value in (float("inf"), float("-inf")):
        return default
    return value


def safe_percent(value):
    """Clamp a percentage into the 0-100 range."""
    value = safe_float(value)
    return min(100.0, max(0.0, value))


def is_windows():
    """Return True when running on a Windows operating system."""
    import platform

    return platform.system().lower() == "windows"


def get_boot_time():
    """Return boot time as a datetime (UTC) or None if unavailable."""
    try:
        return psutil.boot_time()
    except Exception:
        return None
