"""Shared SQLAlchemy instance.

Kept in its own module so models, services and routes can import ``db``
without creating circular imports.
"""

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
