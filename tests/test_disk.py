"""Tests for the disk monitoring service (psutil mocked)."""

from types import SimpleNamespace
from unittest.mock import patch

from app.services.disk_monitor import get_disk_info


def _partition(device, mountpoint, fstype):
    return SimpleNamespace(device=device, mountpoint=mountpoint, fstype=fstype)


@patch(
    "psutil.disk_usage",
    return_value=SimpleNamespace(total=500 * 1024**3, used=250 * 1024**3, free=250 * 1024**3, percent=50.0),
)
@patch(
    "psutil.disk_partitions",
    return_value=[
        _partition("/dev/sda1", "/", "ext4"),
        _partition("/dev/sdb1", "/data", "ext4"),
    ],
)
def test_disk_info_sums_partitions(mock_parts, mock_usage):
    info = get_disk_info()

    assert info["percent"] == 50.0
    assert info["total"] == 2 * 500 * 1024**3
    assert len(info["partitions"]) == 2
    assert info["partitions"][0]["mountpoint"] == "/"
    assert info["partitions"][0]["total_h"].endswith("GB")


@patch(
    "psutil.disk_usage",
    side_effect=PermissionError("cannot read mount"),
)
@patch(
    "psutil.disk_partitions",
    return_value=[_partition("/dev/sda1", "/restricted", "ext4")],
)
def test_disk_handles_permission_errors(mock_parts, mock_usage):
    info = get_disk_info()

    assert len(info["partitions"]) == 1
    assert info["partitions"][0]["error"] == "Access denied or mount not readable"
    assert info["partitions"][0]["total"] == 0
    # Overall usage must not crash and should be 0.
    assert info["percent"] == 0.0


@patch("psutil.disk_partitions", side_effect=OSError("boom"))
def test_disk_handles_partition_list_failure(mock_parts):
    info = get_disk_info()
    assert info["partitions"] == []
    assert info["total"] == 0
