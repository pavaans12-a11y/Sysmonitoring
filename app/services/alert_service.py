"""Alert engine.

Detects threshold violations for CPU, RAM and disk usage, stores alerts in
the database and applies de-duplication so a continuous high-usage period
does not flood the alerts table.

De-duplication rules:
    * An alert is created only when the current value is above the
      threshold.
    * After an alert fires for a metric, further alerts for the same
      metric are suppressed until ``cooldown`` seconds have passed.
    * Once the value drops back below the threshold, the suppression for
      that metric is reset so the next violation triggers a fresh alert.
"""

from datetime import datetime, timedelta, timezone

from app.extensions import db
from app.models.alert import Alert, SEVERITY_CRITICAL, SEVERITY_WARNING

# Metric keys recognised by the alert engine.
VALID_METRICS = ("cpu", "ram", "disk")

# Thresholds above which an alert is considered CRITICAL instead of WARNING.
CRITICAL_FACTOR = 1.15  # e.g. 92% for an 80% warning threshold

# Holds the last alert time per metric (thread-local to the monitor).
_last_alert_at = {}


def check_thresholds(app, cpu, ram, disk, thresholds, cooldown):
    """Check current values against thresholds and create alerts.

    Args:
        app: the Flask application (used for the app context).
        cpu, ram, disk: current usage percentages.
        thresholds: dict with keys CPU_THRESHOLD, RAM_THRESHOLD, DISK_THRESHOLD.
        cooldown: minimum seconds between alerts for the same metric.

    Returns:
        List of dicts describing the alerts that were created.
    """
    created = []
    values = {
        "cpu": (cpu, thresholds["CPU_THRESHOLD"]),
        "ram": (ram, thresholds["RAM_THRESHOLD"]),
        "disk": (disk, thresholds["DISK_THRESHOLD"]),
    }

    with app.app_context():
        for metric, (value, threshold) in values.items():
            if value >= threshold:
                severity = _severity_for(value, threshold)
                if _should_alert(metric, severity, cooldown):
                    message = _build_message(metric, value, threshold)
                    alert = Alert(
                        metric=metric,
                        value=value,
                        threshold=threshold,
                        severity=severity,
                        message=message,
                    )
                    db.session.add(alert)
                    db.session.commit()
                    _last_alert_at[metric] = datetime.now(timezone.utc)
                    created.append(alert.to_dict())
            else:
                # Value is healthy again - allow a future alert to fire.
                _last_alert_at.pop(metric, None)

    return created


def _severity_for(value, threshold):
    """Map a value/threshold pair to a severity level."""
    if value >= threshold * CRITICAL_FACTOR:
        return SEVERITY_CRITICAL
    return SEVERITY_WARNING


def _should_alert(metric, severity, cooldown):
    """Apply the suppression window (and reset logic) for a metric."""
    last = _last_alert_at.get(metric)
    if last is None:
        return True
    elapsed = (datetime.now(timezone.utc) - last).total_seconds()
    return elapsed >= cooldown


def _build_message(metric, value, threshold):
    """Build a readable alert message."""
    labels = {"cpu": "CPU", "ram": "RAM", "disk": "Disk"}
    label = labels.get(metric, metric.upper())
    return (
        f"{label} usage is {value:.1f}% which is above the "
        f"configured threshold of {threshold:.1f}%."
    )


def reset_alert_suppression():
    """Clear in-memory suppression state (used mainly by tests)."""
    _last_alert_at.clear()


def acknowledge_alert(alert_id):
    """Mark an alert as acknowledged. Returns the alert or None."""
    alert = db.session.query(Alert).filter(Alert.id == alert_id).first()
    if alert is None:
        return None
    alert.status = "acknowledged"
    db.session.commit()
    return alert


def prune_alerts(app, keep=2000):
    """Delete the oldest alerts so the table does not grow forever."""
    try:
        with app.app_context():
            total = db.session.query(Alert).count()
            if total > keep:
                overflow = total - keep
                ids = (
                    db.session.query(Alert.id)
                    .order_by(Alert.id.asc())
                    .limit(overflow)
                    .all()
                )
                id_list = [row[0] for row in ids]
                db.session.query(Alert).filter(
                    Alert.id.in_(id_list)
                ).delete(synchronize_session=False)
                db.session.commit()
    except Exception:
        pass
