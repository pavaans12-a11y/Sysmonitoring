"""Database models package.

Importing this package registers every model with the shared ``db`` object
so that ``db.create_all()`` knows about all tables.
"""

from app.models.metric import SystemMetric
from app.models.alert import Alert
from app.models.log import SystemLog
from app.models.process_snapshot import ProcessSnapshot
from app.models.setting import Setting
from app.models.user import User

__all__ = [
    "SystemMetric",
    "Alert",
    "SystemLog",
    "ProcessSnapshot",
    "Setting",
    "User",
]
