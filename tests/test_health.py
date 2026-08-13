"""Tests for the health scoring service."""

from app.services.health_service import compute_health_score

THRESHOLDS = {"CPU_THRESHOLD": 80, "RAM_THRESHOLD": 80, "DISK_THRESHOLD": 90}


def test_idle_system_is_excellent():
    score, status = compute_health_score(10, 30, 40, THRESHOLDS)
    assert score >= 90
    assert status == "Excellent"


def test_moderate_usage_is_good():
    # ~45/48/50% usage with 80/80/90 thresholds -> healthy, but not idle.
    score, status = compute_health_score(45, 48, 50, THRESHOLDS)
    assert 75 <= score < 90
    assert status == "Good"


def test_high_usage_is_warning():
    # ~60/60/65% usage is well above half of the thresholds -> Warning.
    score, status = compute_health_score(60, 60, 65, THRESHOLDS)
    assert 50 <= score < 75
    assert status == "Warning"


def test_critical_usage_is_critical():
    # Usage above the thresholds pushes the score below 50.
    score, status = compute_health_score(90, 90, 95, THRESHOLDS)
    assert score < 50
    assert status == "Critical"


def test_score_bounds():
    for cpu in (0, 25, 50, 75, 100):
        for ram in (0, 50, 100):
            score, _ = compute_health_score(cpu, ram, 50, THRESHOLDS)
            assert 0 <= score <= 100
