"""Service that mirrors log entries into the ``system_logs`` table.

Also provides a logging.Handler so the normal logging calls in the
monitoring service end up in the database automatically.
"""

import logging

from app.models.log import SystemLog

# Maximum number of SystemLog rows kept in the database (pruned lazily).
_MAX_DB_LOGS = 20000


class DBLogHandler(logging.Handler):
    """A logging handler that stores each record in the system_logs table.

    Requires an application context; the Flask app is provided at
    registration time in ``create_app``.
    """

    def __init__(self, app=None):
        super().__init__(level=logging.DEBUG)
        self.app = app

    def emit(self, record):
        try:
            message = self.format(record)
            if not message or len(message) > 1000:
                message = (message or "")[:1000]
            level = record.levelname if record.levelname in (
                "DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL",
            ) else "INFO"
            module = (record.name or "unknown")[:100]
            self._save(level, message, module)
        except Exception:
            # Never let logging break the application.
            self.handleError(record)

    def _save(self, level, message, module):
        app = self.app
        if app is None:
            return
        if app.config.get("TESTING"):
            return
        with app.app_context():
            from app.extensions import db

            db.session.add(SystemLog(level=level, message=message, module=module))
            db.session.commit()


def prune_system_logs(app, keep=_MAX_DB_LOGS):
    """Delete the oldest SystemLog rows so the table does not grow forever."""
    try:
        with app.app_context():
            from app.extensions import db

            total = db.session.query(SystemLog).count()
            if total > keep:
                overflow = total - keep
                ids = (
                    db.session.query(SystemLog.id)
                    .order_by(SystemLog.id.asc())
                    .limit(overflow)
                    .all()
                )
                id_list = [row[0] for row in ids]
                db.session.query(SystemLog).filter(
                    SystemLog.id.in_(id_list)
                ).delete(synchronize_session=False)
                db.session.commit()
    except Exception:
        pass


def add_system_log(app, level, message, module="application"):
    """Add a single row to system_logs (safe outside normal logging flow)."""
    if app is None:
        return
    if app.config.get("TESTING"):
        return
    try:
        with app.app_context():
            from app.extensions import db

            db.session.add(
                SystemLog(level=level, message=str(message)[:1000], module=module)
            )
            db.session.commit()
    except Exception:
        pass
