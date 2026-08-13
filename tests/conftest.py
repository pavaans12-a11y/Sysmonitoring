"""Shared pytest fixtures.

The test application uses an isolated temporary SQLite database and the
background monitoring service is disabled so tests control their own data.
"""

import pytest

from app import create_app


class TestConfig:
    TESTING = True
    SECRET_KEY = "test-secret-key"
    MONITORING_ENABLED = False
    DATABASE_DIR = None  # replaced below
    DATABASE_PATH = None  # replaced below
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    LOGS_DIR = None  # replaced below
    ADMIN_USERNAME = "admin"
    ADMIN_PASSWORD = "admin123"
    CPU_WARNING_THRESHOLD = 80
    RAM_WARNING_THRESHOLD = 80
    DISK_WARNING_THRESHOLD = 90
    ALERT_COOLDOWN = 300
    MONITORING_INTERVAL = 5


@pytest.fixture()
def app(tmp_path):
    """Build a Flask app isolated to a temporary database."""
    TestConfig.DATABASE_DIR = tmp_path
    TestConfig.DATABASE_PATH = tmp_path / "test.db"
    TestConfig.SQLALCHEMY_DATABASE_URI = f"sqlite:///{TestConfig.DATABASE_PATH}"
    TestConfig.LOGS_DIR = tmp_path / "logs"

    application = create_app(TestConfig, start_monitoring=False)
    application.config["TESTING"] = True
    yield application

    from app.extensions import db

    with application.app_context():
        db.session.remove()


@pytest.fixture()
def client(app):
    """A Flask test client for the isolated application."""
    return app.test_client()


@pytest.fixture()
def logged_in_client(client):
    """A test client that has already logged in as admin."""
    client.post(
        "/login",
        data={"username": "admin", "password": "admin123"},
        follow_redirects=False,
    )
    return client
