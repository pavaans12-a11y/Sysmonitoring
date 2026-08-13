"""Alert model: a threshold violation detected by the alert engine."""

from datetime import datetime, timezone

from app.extensions import db
from app.models.metric import utc_now

# Severity levels used by the alert system.
SEVERITY_INFO = "INFO"
SEVERITY_WARNING = "WARNING"
SEVERITY_CRITICAL = "CRITICAL"
SEVERITIES = (SEVERITY_INFO, SEVERITY_WARNING, SEVERITY_CRITICAL)

# Alert statuses.
STATUS_OPEN = "open"
STATUS_ACKNOWLEDGED = "acknowledged"
STATUS_RESOLVED = "resolved"
ALERT_STATUSES = (STATUS_OPEN, STATUS_ACKNOWLEDGED, STATUS_RESOLVED)


class Alert(db.Model):
    """A single threshold-violation alert."""

    __tablename__ = "alerts"

    id = db.Column(db.Integer, primary_key=True)
    timestamp = db.Column(db.DateTime, default=utc_now, index=True, nullable=False)
    metric = db.Column(db.String(50), nullable=False, index=True)
    value = db.Column(db.Float, nullable=False, default=0.0)
    threshold = db.Column(db.Float, nullable=False, default=0.0)
    severity = db.Column(db.String(20), nullable=False, default=SEVERITY_WARNING)
    message = db.Column(db.String(500), nullable=False, default="")
    status = db.Column(db.String(20), nullable=False, default=STATUS_OPEN, index=True)

    def to_dict(self):
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat(),
            "metric": self.metric,
            "value": round(self.value, 2),
            "threshold": round(self.threshold, 2),
            "severity": self.severity,
            "message": self.message,
            "status": self.status,
        }

    def __repr__(self):
        return f"<Alert {self.severity} {self.metric}={self.value:.1f}%>"
