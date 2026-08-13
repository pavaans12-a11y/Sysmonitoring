"""Tests for network monitoring rate calculation and helpers."""

from app.services.network_monitor import get_network_info, _previous

from app.services.helpers import bytes_to_human, seconds_to_uptime


def test_bytes_to_human():
    assert bytes_to_human(0) == "0 B"
    assert bytes_to_human(1024) == "1.00 KB"
    assert bytes_to_human(1536) == "1.50 KB"
    assert bytes_to_human(1024 * 1024) == "1.00 MB"
    assert bytes_to_human(1024**3) == "1.00 GB"


def test_seconds_to_uptime():
    assert seconds_to_uptime(0) == "0s"
    assert seconds_to_uptime(90) == "1m 30s"
    assert seconds_to_uptime(90061) == "1d 1h 1m 1s"


def test_network_rate_calculation():
    # First sample has no previous data -> rates are zero.
    _previous.clear()
    first = get_network_info()
    assert first["upload_rate"] == 0.0
    assert first["download_rate"] == 0.0
    assert first["bytes_sent"] >= 0

    # Simulate a new sample 2 seconds later with more bytes transferred.
    import time

    _previous["time"] = time.time() - 2
    _previous["sent"] = first["bytes_sent"]
    _previous["received"] = first["bytes_received"]

    class FakeCounters:
        bytes_sent = first["bytes_sent"] + 2000
        bytes_recv = first["bytes_received"] + 1000
        packets_sent = first["packets_sent"] + 5
        packets_recv = first["packets_received"] + 4
        errin = 0
        errout = 0

    from unittest.mock import patch

    def _fake_counters(pernic=False):
        if pernic:
            return {}
        return FakeCounters()

    with patch("psutil.net_io_counters", side_effect=_fake_counters):
        second = get_network_info()

    # 2000 bytes over 2s -> ~1000 B/s upload.
    assert 900 <= second["upload_rate"] <= 1100
    assert 400 <= second["download_rate"] <= 600
    assert second["upload_rate_h"].endswith("/s")
