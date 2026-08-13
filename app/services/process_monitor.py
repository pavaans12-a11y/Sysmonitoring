"""Process monitoring service.

Lists running processes with their CPU/memory usage, handling processes
that disappear or that we are not allowed to inspect.
"""

import psutil

from app.services.helpers import safe_float

# Fields requested from psutil (reduces exceptions on old platforms).
_FIELDS = ["pid", "name", "cpu_percent", "memory_percent", "status", "username"]

# Columns the caller may sort by.
SORTABLE_COLUMNS = ("pid", "name", "cpu_percent", "memory_percent", "status")


def get_processes(sort_by="cpu_percent", descending=True, search=None, limit=100):
    """Return a list of running processes.

    Args:
        sort_by: one of SORTABLE_COLUMNS.
        descending: sort newest/largest first when True.
        search: optional substring to filter process names by.
        limit: maximum number of processes to return.

    Processes that terminate while being read are skipped; processes we
    are not allowed to inspect get a username of ``"unknown"``.
    """
    if sort_by not in SORTABLE_COLUMNS:
        sort_by = "cpu_percent"

    # Prime cpu_percent so the first sample is meaningful.
    try:
        psutil.cpu_percent(interval=None)
    except Exception:
        pass

    processes = []
    for proc in psutil.process_iter(_FIELDS):
        try:
            p = proc.info
            name = p.get("name") or ""
            if search and search.lower() not in name.lower():
                continue
            processes.append(
                {
                    "pid": int(p.get("pid") or 0),
                    "name": name,
                    "cpu_percent": round(safe_float(p.get("cpu_percent")), 2),
                    "memory_percent": round(safe_float(p.get("memory_percent")), 2),
                    "status": p.get("status") or "unknown",
                    "username": p.get("username") or "unknown",
                }
            )
        except (psutil.NoSuchProcess, psutil.ZombieProcess):
            # Process ended between iteration and reading - skip silently.
            continue
        except (psutil.AccessDenied, OSError):
            # We cannot inspect this process - record what we know.
            try:
                processes.append(
                    {
                        "pid": int(proc.pid),
                        "name": (proc.name() if hasattr(proc, "name") else "unknown"),
                        "cpu_percent": 0.0,
                        "memory_percent": 0.0,
                        "status": "restricted",
                        "username": "unknown",
                    }
                )
            except Exception:
                continue

    processes.sort(key=lambda p: p.get(sort_by) or 0, reverse=descending)
    return processes[:limit]


def get_process_count():
    """Return the number of running processes (may be 0 on failure)."""
    try:
        return len(psutil.pids())
    except Exception:
        return 0
