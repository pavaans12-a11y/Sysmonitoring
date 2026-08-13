"""JSON API endpoints.

All endpoints are protected and return clean JSON. Errors use the correct
HTTP status codes with a useful ``{"error": ...}`` body.
"""

from datetime import datetime, timedelta, timezone

from flask import Blueprint, jsonify, request

from app.extensions import db
from app.models.alert import Alert
from app.models.log import SystemLog
from app.models.metric import SystemMetric
from app.models.process_snapshot import ProcessSnapshot
from app.routes.auth import login_required
from app.services import disk_monitor, memory_monitor, network_monitor
from app.services import process_monitor as process_service
from app.services import cpu_monitor as cpu_service
from app.services.alert_service import acknowledge_alert
from app.services.health_service import compute_health_score
from app.services.settings_service import get_all_settings, set_setting
from app.services.system_info import get_system_info

api_bp = Blueprint("api", __name__, url_prefix="/api")


def _error(message, status=400):
    """Return a JSON error response."""
    return jsonify({"error": message}), status


# ----------------------------------------------------------------------
# Live system endpoints
# ----------------------------------------------------------------------
@api_bp.route("/system")
@login_required
def api_system():
    """Live summary: cpu, ram, disk, network + uptime + health."""
    try:
        cpu = cpu_service.get_cpu_info()
        memory = memory_monitor.get_memory_info()
        disk = disk_monitor.get_disk_info()
        network = network_monitor.get_network_info()
        system = get_system_info()

        settings = get_all_settings()
        score, status = compute_health_score(
            cpu["usage"], memory["percent"], disk["percent"], settings
        )

        return jsonify(
            {
                "cpu": cpu,
                "memory": memory,
                "disk": disk,
                "network": network,
                "system": system,
                "health": {"score": score, "status": status},
                "last_updated": datetime.now(timezone.utc).isoformat(),
            }
        )
    except Exception as exc:  # noqa: BLE001
        return _error(f"Could not collect system information: {exc}", 500)


@api_bp.route("/cpu")
@login_required
def api_cpu():
    try:
        return jsonify(cpu_service.get_cpu_info())
    except Exception as exc:  # noqa: BLE001
        return _error(str(exc), 500)


@api_bp.route("/memory")
@login_required
def api_memory():
    try:
        return jsonify(memory_monitor.get_memory_info())
    except Exception as exc:  # noqa: BLE001
        return _error(str(exc), 500)


@api_bp.route("/disk")
@login_required
def api_disk():
    try:
        return jsonify(disk_monitor.get_disk_info())
    except Exception as exc:  # noqa: BLE001
        return _error(str(exc), 500)


@api_bp.route("/network")
@login_required
def api_network():
    try:
        return jsonify(network_monitor.get_network_info())
    except Exception as exc:  # noqa: BLE001
        return _error(str(exc), 500)


@api_bp.route("/processes")
@login_required
def api_processes():
    """List processes; optionally record a snapshot (record=true)."""
    sort_by = request.args.get("sort_by", "cpu_percent")
    descending = request.args.get("descending", "1") in ("1", "true")
    search = request.args.get("search")
    limit = request.args.get("limit", default=100, type=int)
    limit = min(max(limit, 1), 500)

    try:
        processes = process_service.get_processes(
            sort_by=sort_by, descending=descending, search=search, limit=limit
        )
    except Exception as exc:  # noqa: BLE001
        return _error(f"Could not list processes: {exc}", 500)

    if request.args.get("record") in ("1", "true"):
        _record_process_snapshot(processes)

    return jsonify(
        {
            "count": len(processes),
            "total_processes": process_service.get_process_count(),
            "processes": processes,
        }
    )


def _record_process_snapshot(processes, keep=5000):
    """Persist a process snapshot for the history page, pruned by count."""
    try:
        snapshot_time = datetime.now(timezone.utc)
        for proc in processes[:50]:
            db.session.add(
                ProcessSnapshot(
                    timestamp=snapshot_time,
                    pid=proc["pid"],
                    process_name=proc["name"],
                    cpu_percent=proc["cpu_percent"],
                    memory_percent=proc["memory_percent"],
                    status=proc["status"],
                )
            )
        db.session.commit()
        total = db.session.query(ProcessSnapshot).count()
        if total > keep:
            overflow = total - keep
            ids = (
                db.session.query(ProcessSnapshot.id)
                .order_by(ProcessSnapshot.id.asc())
                .limit(overflow)
                .all()
            )
            db.session.query(ProcessSnapshot).filter(
                ProcessSnapshot.id.in_([row[0] for row in ids])
            ).delete(synchronize_session=False)
            db.session.commit()
    except Exception:
        pass


# ----------------------------------------------------------------------
# Historical data endpoints
# ----------------------------------------------------------------------
def _parse_limit():
    limit = request.args.get("limit", default=60, type=int)
    return min(max(limit, 1), 1000)


@api_bp.route("/metrics")
@login_required
def api_metrics():
    """Historical SystemMetric rows (newest first by default)."""
    limit = _parse_limit()
    hours = request.args.get("hours", type=int)
    query = db.session.query(SystemMetric)

    if hours:
        since = datetime.now(timezone.utc) - timedelta(hours=hours)
        query = query.filter(SystemMetric.timestamp >= since)

    rows = query.order_by(SystemMetric.timestamp.desc()).limit(limit).all()
    data = [row.to_dict() for row in rows]
    # Return in ascending time order for charts.
    data.reverse()
    return jsonify({"count": len(data), "metrics": data})


@api_bp.route("/logs")
@login_required
def api_logs():
    """Recent system_logs rows, optionally filtered by level."""
    limit = _parse_limit()
    level = request.args.get("level")
    query = db.session.query(SystemLog)
    if level:
        query = query.filter(SystemLog.level == level.upper())
    rows = query.order_by(SystemLog.timestamp.desc()).limit(limit).all()
    return jsonify({"count": len(rows), "logs": [row.to_dict() for row in rows]})


@api_bp.route("/alerts")
@login_required
def api_alerts():
    """Recent alerts, optionally filtered by severity or status."""
    limit = _parse_limit()
    severity = request.args.get("severity")
    status = request.args.get("status")
    query = db.session.query(Alert)
    if severity:
        query = query.filter(Alert.severity == severity.upper())
    if status:
        query = query.filter(Alert.status == status.lower())
    rows = query.order_by(Alert.timestamp.desc()).limit(limit).all()
    return jsonify({"count": len(rows), "alerts": [row.to_dict() for row in rows]})


@api_bp.route("/alerts/<int:alert_id>/acknowledge", methods=["POST"])
@login_required
def api_acknowledge_alert(alert_id):
    alert = acknowledge_alert(alert_id)
    if alert is None:
        return _error("Alert not found", 404)
    return jsonify({"status": "ok", "alert": alert.to_dict()})


@api_bp.route("/settings")
@login_required
def api_get_settings():
    """Current thresholds and monitoring interval."""
    settings = get_all_settings()
    return jsonify(
        {
            "cpu_threshold": settings["CPU_THRESHOLD"],
            "ram_threshold": settings["RAM_THRESHOLD"],
            "disk_threshold": settings["DISK_THRESHOLD"],
            "monitoring_interval": settings["MONITORING_INTERVAL"],
            "alert_cooldown": settings["ALERT_COOLDOWN"],
            "monitoring_enabled": _monitoring_running(),
        }
    )


@api_bp.route("/settings", methods=["POST"])
@login_required
def api_update_settings():
    """Update thresholds / interval with validation."""
    payload = request.get_json(silent=True) or {}
    updates = {
        "cpu_threshold": ("CPU_THRESHOLD", 1, 100),
        "ram_threshold": ("RAM_THRESHOLD", 1, 100),
        "disk_threshold": ("DISK_THRESHOLD", 1, 100),
        "monitoring_interval": ("MONITORING_INTERVAL", 1, 3600),
        "alert_cooldown": ("ALERT_COOLDOWN", 0, 86400),
    }

    errors = []
    for field, (key, low, high) in updates.items():
        if field not in payload:
            continue
        try:
            value = float(payload[field])
        except (TypeError, ValueError):
            errors.append(f"{field} must be a number.")
            continue
        if value < low or value > high:
            errors.append(f"{field} must be between {low} and {high}.")
            continue
        set_setting(key, value)

    if errors:
        return _error("; ".join(errors), 400)

    return jsonify({"status": "ok", "settings": get_all_settings()})


def _monitoring_running():
    """Return whether the monitoring thread is active (via current app)."""
    from flask import current_app

    return bool(getattr(current_app, "monitoring_service", None) and
                current_app.monitoring_service.is_running())
