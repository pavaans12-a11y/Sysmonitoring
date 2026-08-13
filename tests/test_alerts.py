"""Tests for the alert engine: threshold logic, severity and de-duplication."""

from types import SimpleNamespace

from app.extensions import db
from app.models.alert import Alert
from app.services.alert_service import (
    acknowledge_alert,
    check_thresholds,
    reset_alert_suppression,
)

THRESHOLDS = {"CPU_THRESHOLD": 80, "RAM_THRESHOLD": 80, "DISK_THRESHOLD": 90}


def test_no_alert_below_threshold(app):
    reset_alert_suppression()
    created = check_thresholds(
        app, cpu=40, ram=50, disk=60, thresholds=THRESHOLDS, cooldown=0
    )
    assert created == []
    with app.app_context():
        assert db.session.query(Alert).count() == 0


def test_alert_when_threshold_crossed(app):
    reset_alert_suppression()
    created = check_thresholds(
        app, cpu=95, ram=50, disk=60, thresholds=THRESHOLDS, cooldown=0
    )
    assert len(created) == 1
    assert created[0]["metric"] == "cpu"
    assert created[0]["value"] == 95.0
    assert created[0]["threshold"] == 80.0

    with app.app_context():
        row = db.session.query(Alert).first()
        assert row.severity == "CRITICAL"  # 95 >= 80 * 1.15
        assert row.status == "open"


def test_warning_vs_critical_severity(app):
    reset_alert_suppression()
    created = check_thresholds(
        app, cpu=85, ram=50, disk=60, thresholds=THRESHOLDS, cooldown=0
    )
    assert created[0]["severity"] == "WARNING"

    reset_alert_suppression()
    created = check_thresholds(
        app, cpu=95, ram=50, disk=60, thresholds=THRESHOLDS, cooldown=0
    )
    assert created[0]["severity"] == "CRITICAL"


def test_multiple_metrics_alert_independently(app):
    reset_alert_suppression()
    created = check_thresholds(
        app, cpu=90, ram=90, disk=95, thresholds=THRESHOLDS, cooldown=0
    )
    metrics = {a["metric"] for a in created}
    assert metrics == {"cpu", "ram", "disk"}


def test_alert_suppression_within_cooldown(app):
    reset_alert_suppression()
    created1 = check_thresholds(
        app, cpu=90, ram=50, disk=60, thresholds=THRESHOLDS, cooldown=300
    )
    # Immediately after, the same metric must be suppressed.
    created2 = check_thresholds(
        app, cpu=91, ram=50, disk=60, thresholds=THRESHOLDS, cooldown=300
    )
    assert len(created1) == 1
    assert created2 == []

    with app.app_context():
        assert db.session.query(Alert).count() == 1


def test_recovery_resets_suppression(app):
    reset_alert_suppression()
    check_thresholds(app, cpu=90, ram=50, disk=60, thresholds=THRESHOLDS, cooldown=300)
    # Value recovers below threshold.
    check_thresholds(app, cpu=30, ram=50, disk=60, thresholds=THRESHOLDS, cooldown=300)
    # Violation again should fire a fresh alert.
    created = check_thresholds(
        app, cpu=91, ram=50, disk=60, thresholds=THRESHOLDS, cooldown=300
    )
    assert len(created) == 1
    with app.app_context():
        assert db.session.query(Alert).count() == 2


def test_acknowledge_alert(app):
    reset_alert_suppression()
    check_thresholds(app, cpu=90, ram=50, disk=60, thresholds=THRESHOLDS, cooldown=0)
    with app.app_context():
        alert = db.session.query(Alert).first()
        alert_id = alert.id

    with app.app_context():
        acknowledged = acknowledge_alert(alert_id)
        assert acknowledged is not None
        assert acknowledged.status == "acknowledged"
        assert db.session.get(Alert, alert_id).status == "acknowledged"

    with app.app_context():
        assert acknowledge_alert(99999) is None


def test_settings_round_trip(app):
    from app.services.settings_service import get_all_settings, set_setting

    with app.app_context():
        set_setting("CPU_THRESHOLD", 42.0)
        settings = get_all_settings()
    assert settings["CPU_THRESHOLD"] == 42.0
