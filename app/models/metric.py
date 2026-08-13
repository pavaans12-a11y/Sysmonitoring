"""SystemMetric model: one row per monitoring cycle."""

from datetime import datetime, timezone

from app.extensions import db


def utc_now():
    """Return a timezone-aware UTC datetime (SQLite stores it as text)."""
    return datetime.now(timezone.utc)


class SystemMetric(db.Model):
    """Snapshot of the most important system values for one cycle."""

    __tablename__ = "system_metrics"

    id = db.Column(db.Integer, primary_key=True)
    timestamp = db.Column(db.DateTime, default=utc_now, index=True, nullable=False)
    cpu_usage = db.Column(db.Float, nullable=False, default=0.0)
    ram_usage = db.Column(db.Float, nullable=False, default=0.0)
    disk_usage = db.Column(db.Float, nullable=False, default=0.0)
    network_sent = db.Column(db.BigInteger, nullable=False, default=0)
    network_received = db.Column(db.BigInteger, nullable=False, default=0)

    def to_dict(self):
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat(),
            "cpu_usage": round(self.cpu_usage, 2),
            "ram_usage": round(self.ram_usage, 2),
            "disk_usage": round(self.disk_usage, 2),
            "network_sent": self.network_sent,
            "network_received": self.network_received,
        }

    def __repr__(self):
        return f"<SystemMetric {self.timestamp} cpu={self.cpu_usage:.1f}%>"
