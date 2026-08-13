"""Setting model: persistent key/value configuration for the app.

Used so threshold values and the monitoring interval edited on the
settings page survive application restarts.
"""

from app.extensions import db


class Setting(db.Model):
    """A single configuration key/value pair."""

    __tablename__ = "settings"

    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(100), unique=True, nullable=False)
    value = db.Column(db.String(200), nullable=False, default="")

    def __repr__(self):
        return f"<Setting {self.key}={self.value}>"
