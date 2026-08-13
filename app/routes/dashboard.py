"""Page routes for the web dashboard."""

from flask import Blueprint, redirect, render_template, session, url_for

from app.routes.auth import login_required
from app.services.settings_service import get_all_settings

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
def index():
    """Redirect the root URL to the dashboard (or login)."""
    if session.get("user_id"):
        return redirect(url_for("dashboard.dashboard"))
    return redirect(url_for("auth.login"))


@dashboard_bp.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html")


@dashboard_bp.route("/system-info")
@login_required
def system_info():
    return render_template("system_info.html")


@dashboard_bp.route("/processes")
@login_required
def processes():
    return render_template("processes.html")


@dashboard_bp.route("/logs")
@login_required
def logs():
    return render_template("logs.html")


@dashboard_bp.route("/alerts")
@login_required
def alerts():
    return render_template("alerts.html")


@dashboard_bp.route("/metrics")
@login_required
def metrics():
    return render_template("metrics.html")


@dashboard_bp.route("/settings")
@login_required
def settings():
    return render_template("settings.html")
