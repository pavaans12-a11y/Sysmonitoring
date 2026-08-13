"""SystemLog model: application / monitoring events stored in the database."""

from app.extensions import db
from app.models.metric import utc_now


class SystemLog(db.Model):
    """One log entry mirroring the file-based logs for web display."""

    __tablename__ = "system_logs"

    id = db.Column(db.Integer, primary_key=True)
    timestamp = db.Column(db.DateTime, default=utc_now, index=True, nullable=False)
    level = db.Column(db.String(20), nullable=False, index=True, default="INFO")
    message = db.Column(db.String(1000), nullable=False, default="")
    module = db.Column(db.String(100), nullable=False, default="")

    def to_dict(self):
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat(),
            "level": self.level,
            "message": self.message,
            "module": self.module,
        }

    def __repr__(self):
        return f"<SystemLog {self.level} {self.module} {self.message[:40]}>"
