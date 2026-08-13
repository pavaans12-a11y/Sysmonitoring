"""Network monitoring service.

Collects counters (bytes/packets sent and received) and estimates current
upload/download rates by comparing successive measurements.
"""

import time

import psutil

from app.services.helpers import bytes_to_human, safe_float

# Module-level storage for the previous sample used in rate calculation.
_previous = {"time": None, "sent": None, "received": None}


def get_network_info():
    """Return overall network counters and per-interface details."""
    info = {
        "bytes_sent": 0,
        "bytes_received": 0,
        "packets_sent": 0,
        "packets_received": 0,
        "errors": 0,
        "sent_h": "0 B",
        "received_h": "0 B",
        "upload_rate": 0.0,
        "download_rate": 0.0,
        "upload_rate_h": "0 B/s",
        "download_rate_h": "0 B/s",
        "interfaces": [],
    }

    try:
        counters = psutil.net_io_counters()
    except Exception:
        return info

    info["bytes_sent"] = int(safe_float(getattr(counters, "bytes_sent", 0)))
    info["bytes_received"] = int(safe_float(getattr(counters, "bytes_recv", 0)))
    info["packets_sent"] = int(safe_float(getattr(counters, "packets_sent", 0)))
    info["packets_received"] = int(safe_float(getattr(counters, "packets_recv", 0)))
    info["errors"] = int(safe_float(getattr(counters, "errin", 0))) + int(
        safe_float(getattr(counters, "errout", 0))
    )
    info["sent_h"] = bytes_to_human(info["bytes_sent"])
    info["received_h"] = bytes_to_human(info["bytes_received"])

    upload, download, elapsed = _calculate_rates(info)
    info["upload_rate"] = upload
    info["download_rate"] = download
    info["upload_rate_h"] = bytes_to_human(upload) + "/s"
    info["download_rate_h"] = bytes_to_human(download) + "/s"

    info["interfaces"] = _get_interfaces()

    # Store this sample as the base for the next rate calculation.
    _previous["time"] = time.time()
    _previous["sent"] = info["bytes_sent"]
    _previous["received"] = info["bytes_received"]
    _previous["elapsed"] = elapsed

    return info


def _calculate_rates(info):
    """Compute upload/download bytes per second since the last sample."""
    now = time.time()
    prev_time = _previous.get("time")
    prev_sent = _previous.get("sent")
    prev_received = _previous.get("received")

    if prev_time is None or prev_sent is None or prev_received is None:
        return 0.0, 0.0, now

    elapsed = max(now - prev_time, 0.001)
    upload = max(info["bytes_sent"] - prev_sent, 0) / elapsed
    download = max(info["bytes_received"] - prev_received, 0) / elapsed
    return round(upload, 2), round(download, 2), now


def _get_interfaces():
    """Return per-interface counter information (may be empty)."""
    interfaces = []
    try:
        data = psutil.net_io_counters(pernic=True)
    except Exception:
        return interfaces

    for name, counters in data.items():
        interfaces.append(
            {
                "name": name,
                "bytes_sent": int(safe_float(getattr(counters, "bytes_sent", 0))),
                "bytes_received": int(
                    safe_float(getattr(counters, "bytes_recv", 0))
                ),
                "packets_sent": int(safe_float(getattr(counters, "packets_sent", 0))),
                "packets_received": int(
                    safe_float(getattr(counters, "packets_recv", 0))
                ),
                "sent_h": bytes_to_human(getattr(counters, "bytes_sent", 0)),
                "received_h": bytes_to_human(getattr(counters, "bytes_recv", 0)),
            }
        )
    return interfaces
