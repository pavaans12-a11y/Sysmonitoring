"""Tests for the memory monitoring service (psutil mocked)."""

from types import SimpleNamespace
from unittest.mock import patch

from app.services.memory_monitor import get_memory_info


@patch(
    "psutil.virtual_memory",
    return_value=SimpleNamespace(
        total=16 * 1024**3,  # 16 GiB
        used=8 * 1024**3,
        available=6 * 1024**3,
        free=6 * 1024**3,
        percent=50.0,
    ),
)
def test_memory_info_values(mock_vm):
    info = get_memory_info()

    assert info["total"] == 16 * 1024**3
    assert info["used"] == 8 * 1024**3
    assert info["available"] == 6 * 1024**3
    assert info["percent"] == 50.0
    # Human readable conversions are present and consistent.
    assert info["total_h"].endswith("GB")
    assert info["total_h"].startswith("16")
    assert info["used_h"].startswith("8")


@patch(
    "psutil.virtual_memory",
    return_value=SimpleNamespace(
        total=2 * 1024**3,
        used=1024**3,
        available=512 * 1024**2,
        percent=50.0,
        # 'free' intentionally absent to test the fallback path.
    ),
)
def test_memory_info_free_fallback(mock_vm):
    info = get_memory_info()
    assert info["free"] == info["available"]


@patch("psutil.virtual_memory", side_effect=OSError("denied"))
def test_memory_error_returns_empty_defaults(mock_vm):
    info = get_memory_info()
    assert info["total"] == 0
    assert info["percent"] == 0.0
