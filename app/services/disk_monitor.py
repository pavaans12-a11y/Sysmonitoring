"""Disk monitoring service.

Collects partition and overall usage information, handling permission
errors and inaccessible partitions gracefully.
"""

import psutil

from app.services.helpers import bytes_to_human, safe_float, safe_percent


def get_disk_info():
    """Return overall disk usage plus a list of usable partitions.

    The overall usage is the sum of every readable physical partition.
    Optical drives and other exotic devices are excluded.
    """
    partitions = _get_partitions()

    total = sum(p["total"] for p in partitions)
    used = sum(p["used"] for p in partitions)
    free = sum(p["free"] for p in partitions)
    percent = (safe_float(used) / safe_float(total) * 100) if total else 0.0

    return {
        "total": total,
        "used": used,
        "free": free,
        "percent": safe_percent(percent),
        "total_h": bytes_to_human(total),
        "used_h": bytes_to_human(used),
        "free_h": bytes_to_human(free),
        "partitions": partitions,
    }


def _get_partitions():
    """Return per-partition usage, skipping devices we cannot read."""
    partitions = []
    try:
        raw_partitions = psutil.disk_partitions(all=False)
    except Exception:
        return partitions

    for part in raw_partitions:
        # Skip CD/DVD drives and floppy disks.
        device = (part.device or "").lower()
        if device.startswith(("cd", "/dev/cdrom", "/dev/fd", "a:")):
            continue
        entry = {
            "device": part.device,
            "mountpoint": part.mountpoint,
            "fstype": part.fstype,
            "total": 0,
            "used": 0,
            "free": 0,
            "percent": 0.0,
            "total_h": "0 B",
            "used_h": "0 B",
            "free_h": "0 B",
        }
        try:
            usage = psutil.disk_usage(part.mountpoint)
        except (PermissionError, OSError):
            # Some mounts (e.g. certain pseudo-filesystems) are not readable.
            entry["error"] = "Access denied or mount not readable"
            partitions.append(entry)
            continue
        entry["total"] = int(safe_float(usage.total))
        entry["used"] = int(safe_float(usage.used))
        entry["free"] = int(safe_float(usage.free))
        entry["percent"] = safe_percent(usage.percent)
        entry["total_h"] = bytes_to_human(entry["total"])
        entry["used_h"] = bytes_to_human(entry["used"])
        entry["free_h"] = bytes_to_human(entry["free"])
        partitions.append(entry)

    return partitions
