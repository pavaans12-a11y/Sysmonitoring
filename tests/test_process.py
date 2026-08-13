"""Tests for the process monitoring service (psutil mocked)."""

from types import SimpleNamespace
from unittest.mock import patch

from app.services.process_monitor import get_processes


class FakeProc:
    def __init__(self, pid, name, cpu, mem, status, username):
        self.pid = pid
        self._info = {
            "pid": pid,
            "name": name,
            "cpu_percent": cpu,
            "memory_percent": mem,
            "status": status,
            "username": username,
        }

    @property
    def info(self):
        return self._info


def _processes():
    return [
        FakeProc(1, "python", 50.0, 10.0, "running", "pavan"),
        FakeProc(2, "chrome", 90.0, 20.0, "running", "pavan"),
        FakeProc(3, "vscode", 5.0, 8.0, "sleeping", "pavan"),
    ]


@patch("psutil.process_iter", return_value=_processes())
@patch("psutil.cpu_percent", return_value=0.0)
def test_processes_default_sort_by_cpu(mock_cpu, mock_iter):
    procs = get_processes()
    assert procs[0]["name"] == "chrome"  # highest CPU first
    assert procs[-1]["name"] == "vscode"


@patch("psutil.process_iter", return_value=_processes())
@patch("psutil.cpu_percent", return_value=0.0)
def test_processes_sort_by_memory(mock_cpu, mock_iter):
    procs = get_processes(sort_by="memory_percent")
    assert procs[0]["name"] == "chrome"
    assert procs[-1]["name"] == "vscode"


@patch("psutil.process_iter", return_value=_processes())
@patch("psutil.cpu_percent", return_value=0.0)
def test_processes_search(mock_cpu, mock_iter):
    procs = get_processes(search="chro")
    assert len(procs) == 1
    assert procs[0]["name"] == "chrome"


def test_processes_skip_vanishing_processes():
    import psutil as real_psutil

    class VanishingProc:
        @property
        def info(self):
            raise real_psutil.NoSuchProcess(999)

    with patch("psutil.process_iter", return_value=[VanishingProc()]):
        with patch("psutil.cpu_percent", return_value=0.0):
            procs = get_processes()
    assert procs == []
