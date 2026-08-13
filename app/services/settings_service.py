"""Settings service.

Thresholds and the monitoring interval are stored in the ``settings``
table so changes made on the settings page survive restarts. Values fall
back to the values in ``config.py`` when not present in the database.
"""

from app.extensions import db
from app.models.setting import Setting

DEFAULT_KEYS = {
    "CPU_THRESHOLD": 80.0,
    "RAM_THRESHOLD": 80.0,
    "DISK_THRESHOLD": 90.0,
    "MONITORING_INTERVAL": 5.0,
    "ALERT_COOLDOWN": 300.0,
}

VALID_KEYS = set(DEFAULT_KEYS)


def get_setting(key, default=None):
    """Return the stored value for ``key`` or ``default``."""
    row = db.session.query(Setting).filter(Setting.key == key).first()
    if row is None:
        return default
    return row.value


def get_all_settings():
    """Return a dict of every known setting (DB value or default)."""
    result = {}
    rows = {row.key: row.value for row in db.session.query(Setting).all()}
    for key, default in DEFAULT_KEYS.items():
        raw = rows.get(key)
        result[key] = float(raw) if raw not in (None, "") else default
    return result


def set_setting(key, value):
    """Create or update a setting. Returns True on success."""
    if key not in VALID_KEYS:
        return False
    row = db.session.query(Setting).filter(Setting.key == key).first()
    if row is None:
        row = Setting(key=key, value=str(value))
        db.session.add(row)
    else:
        row.value = str(value)
    db.session.commit()
    return True
