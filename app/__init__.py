"""Application factory.

``create_app`` builds and configures the Flask application, initialises
the database, registers blueprints and CLI commands, sets up logging and
starts the background monitoring service.
"""

import logging
import sys
from pathlib import Path

from flask import Flask, render_template, request

from config import Config

# Importing the models package registers every model with SQLAlchemy so that
# db.create_all() knows about all tables.
from app import models  # noqa: F401

# The shared SQLAlchemy instance.
from app.extensions import db

logger = logging.getLogger("application")


def create_app(config_class=Config, start_monitoring=None):
    """Create and configure the Flask application.

    Args:
        config_class: configuration class/object to use (default: Config).
        start_monitoring: override for MONITORING_ENABLED (mainly for tests).
    """
    app = Flask(__name__)
    app.config.from_object(config_class)

    if start_monitoring is not None:
        app.config["MONITORING_ENABLED"] = bool(start_monitoring)

    # ------------------------------------------------------------------
    # Directories
    # ------------------------------------------------------------------
    db_dir = Path(app.config["DATABASE_PATH"]).parent
    db_dir.mkdir(parents=True, exist_ok=True)
    Path(app.config["LOGS_DIR"]).mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    # Database
    # ------------------------------------------------------------------
    db.init_app(app)
    with app.app_context():
        _enable_sqlite_wal()
        db.create_all()

    # ------------------------------------------------------------------
    # Logging (file loggers + a handler that mirrors into the DB)
    # ------------------------------------------------------------------
    from app.logging_config import setup_logging
    from app.services.log_service import DBLogHandler

    setup_logging(app.config["LOGS_DIR"])

    def _has_db_handler(name):
        return any(isinstance(h, DBLogHandler) for h in logging.getLogger(name).handlers)

    if not _has_db_handler("application"):
        logging.getLogger("application").addHandler(DBLogHandler(app))
    # The error logger records ERROR+ records; route them to the DB too.
    if not _has_db_handler("error"):
        logging.getLogger("error").addHandler(DBLogHandler(app))
    # 'error' logger does not propagate to root; its own handler writes files.
    logging.getLogger("error").propagate = False

    # ------------------------------------------------------------------
    # Blueprints
    # ------------------------------------------------------------------
    from app.routes.api import api_bp
    from app.routes.auth import auth_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.logs import logs_bp

    app.register_blueprint(api_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(logs_bp)

    # ------------------------------------------------------------------
    # CLI commands
    # ------------------------------------------------------------------
    register_cli_commands(app)

    # ------------------------------------------------------------------
    # Error handlers
    # ------------------------------------------------------------------
    register_error_handlers(app)

    # ------------------------------------------------------------------
    # First admin account (only when the users table is empty)
    # ------------------------------------------------------------------
    with app.app_context():
        _bootstrap_admin(app)

    # ------------------------------------------------------------------
    # Monitoring service
    # ------------------------------------------------------------------
    from app.services.monitoring_service import MonitoringService

    app.monitoring_service = MonitoringService(app)
    app.monitoring_service.start()

    return app


def _enable_sqlite_wal():
    """Use WAL journal mode so the monitor thread can write while reads happen."""
    try:
        db.session.execute(db.text("PRAGMA journal_mode=WAL"))
        db.session.execute(db.text("PRAGMA synchronous=NORMAL"))
    except Exception:
        pass


def _bootstrap_admin(app):
    """Create the first admin user if none exist yet.

    Credentials come from ADMIN_USERNAME / ADMIN_PASSWORD environment
    variables, or fall back to admin/admin123 with a clear warning.
    """
    from app.models.user import User

    if db.session.query(User).count() > 0:
        return

    username = app.config.get("ADMIN_USERNAME", "admin")
    password = app.config.get("ADMIN_PASSWORD", "admin123")

    admin = User(username=username)
    admin.set_password(password)
    db.session.add(admin)
    db.session.commit()

    if username == "admin" and password == "admin123":
        logger.warning(
            "Created the default admin account (admin/admin123). "
            "Change the password or set ADMIN_USERNAME/ADMIN_PASSWORD "
            "in your .env file before production use."
        )
    else:
        logger.info("Created the initial admin account for user '%s'.", username)


def register_cli_commands(app):
    """Register Flask CLI commands (run with: flask create-admin ...)."""

    @app.cli.command("create-admin")
    def create_admin():
        """Create or reset an admin user account."""
        from app.models.user import User

        username = input("Username [admin]: ").strip() or "admin"
        password = input("Password [admin123]: ").strip() or "admin123"
        with app.app_context():
            user = db.session.query(User).filter(User.username == username).first()
            if user is None:
                user = User(username=username)
                db.session.add(user)
            user.set_password(password)
            db.session.commit()
        print(f"Admin account '{username}' created/updated.")

    @app.cli.command("init-db")
    def init_db():
        """Create all database tables (safe to run repeatedly)."""
        with app.app_context():
            db.create_all()
        print("Database initialised.")

    @app.cli.command("reset-db")
    def reset_db():
        """Drop and recreate all tables (destroys all data)."""
        with app.app_context():
            db.drop_all()
            db.create_all()
        print("Database reset.")

    @app.cli.command("start-monitoring")
    def start_monitoring():
        """Start the background monitoring service manually."""
        app.monitoring_service.start()
        print("Monitoring service started.")

    @app.cli.command("stop-monitoring")
    def stop_monitoring():
        """Stop the background monitoring service."""
        app.monitoring_service.stop()
        print("Monitoring service stopped.")


def register_error_handlers(app):
    """Friendly JSON/HTML error pages instead of raw tracebacks."""

    @app.errorhandler(404)
    def not_found(exc):
        logger.warning("404 for %s", request.path)
        if request.path.startswith("/api/"):
            return {"error": "Not found"}, 404
        return render_template("404.html"), 404

    @app.errorhandler(500)
    def server_error(exc):
        logging.getLogger("error").exception(
            "Unhandled error on %s: %s", request.path, exc
        )
        if request.path.startswith("/api/"):
            return {"error": "Internal server error"}, 500
        return render_template("500.html"), 500

    @app.errorhandler(403)
    def forbidden(exc):
        if request.path.startswith("/api/"):
            return {"error": "Forbidden"}, 403
        return render_template("403.html"), 403
