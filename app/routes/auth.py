"""Authentication routes: login, logout and the login page."""

from functools import wraps

from flask import Blueprint, redirect, render_template, request, session, url_for

from app.extensions import db
from app.models.user import User

auth_bp = Blueprint("auth", __name__)


def login_required(view):
    """Decorator that redirects unauthenticated users to the login page."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            if request.path.startswith("/api/"):
                return {"error": "Authentication required"}, 401
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Render the login page and handle credential validation."""
    if session.get("user_id"):
        return redirect(url_for("dashboard.dashboard"))

    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user = db.session.query(User).filter(User.username == username).first()
        if user is None or not user.check_password(password):
            error = "Invalid username or password."
        else:
            session.clear()
            session["user_id"] = user.id
            session["username"] = user.username
            next_url = request.args.get("next")
            if next_url and next_url.startswith("/"):
                return redirect(next_url)
            return redirect(url_for("dashboard.dashboard"))

    return render_template("login.html", error=error)


@auth_bp.route("/logout")
def logout():
    """End the session and return to the login page."""
    session.clear()
    return redirect(url_for("auth.login"))
