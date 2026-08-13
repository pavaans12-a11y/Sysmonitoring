"""Tests for the CPU monitoring service.

psutil is mocked so the tests do not depend on the real machine state.
"""

from types import SimpleNamespace
from unittest.mock import patch

import psutil

from app.services.cpu_monitor import get_cpu_info, measure_usage


class _FakeCPUStats(SimpleNamespace):
    pass


@patch("psutil.cpu_freq", return_value=SimpleNamespace(current=2400, max=3200))
@patch("psutil.cpu_count", side_effect=lambda logical=True: 8 if logical else 4)
@patch(
    "psutil.cpu_percent",
    side_effect=[42.5, [35.0, 50.0, 40.0, 45.0]],
)
def test_get_cpu_info_returns_real_values(mock_percent, mock_count, mock_freq):
    info = get_cpu_info()

    assert info["usage"] == 42.5
    assert info["cores"] == 4
    assert info["logical_cores"] == 8
    assert info["frequency"] == 2400
    assert info["max_frequency"] == 3200
    assert info["per_core"] == [35.0, 50.0, 40.0, 45.0]
    assert 0 <= info["usage"] <= 100


@patch(
    "psutil.cpu_percent",
    side_effect=[0.0, 12.3],
)
def test_measure_usage_returns_percent(mock_percent):
    usage = measure_usage(interval=0.001)
    assert usage == 12.3
    assert 0 <= usage <= 100


@patch(
    "psutil.cpu_percent",
    side_effect=psutil.Error("boom"),
)
@patch(
    "psutil.cpu_count",
    side_effect=psutil.Error("boom"),
)
@patch(
    "psutil.cpu_freq",
    side_effect=psutil.Error("boom"),
)
def test_cpu_errors_do_not_raise(mock_percent, mock_count, mock_freq):
    # Every psutil call raising must not crash the service.
    info = get_cpu_info()
    assert info["usage"] == 0.0
    assert info["cores"] == 0
