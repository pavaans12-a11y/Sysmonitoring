"""ProcessSnapshot model: running processes observed at a point in time."""

from app.extensions import db
from app.models.metric import utc_now


class ProcessSnapshot(db.Model):
    """A row for one process observed during a collection cycle."""

    __tablename__ = "process_snapshots"

    id = db.Column(db.Integer, primary_key=True)
    timestamp = db.Column(db.DateTime, default=utc_now, index=True, nullable=False)
    pid = db.Column(db.Integer, nullable=False, index=True)
    process_name = db.Column(db.String(200), nullable=False, default="")
    cpu_percent = db.Column(db.Float, nullable=False, default=0.0)
    memory_percent = db.Column(db.Float, nullable=False, default=0.0)
    status = db.Column(db.String(50), nullable=False, default="")

    def to_dict(self):
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat(),
            "pid": self.pid,
            "process_name": self.process_name,
            "cpu_percent": round(self.cpu_percent, 2),
            "memory_percent": round(self.memory_percent, 2),
            "status": self.status,
        }

    def __repr__(self):
        return f"<ProcessSnapshot pid={self.pid} {self.process_name}>"
