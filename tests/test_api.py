"""Tests for the JSON API endpoints."""

import json

from app.extensions import db
from app.models.log import SystemLog
from app.models.metric import SystemMetric


def test_api_requires_authentication(client):
    response = client.get("/api/system")
    assert response.status_code == 401

    response = client.get("/api/cpu")
    assert response.status_code == 401


def test_dashboard_requires_login(client):
    response = client.get("/dashboard")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_system_endpoint_shape(logged_in_client):
    response = logged_in_client.get("/api/system")
    assert response.status_code == 200
    data = response.get_json()

    assert "cpu" in data
    assert "memory" in data
    assert "disk" in data
    assert "network" in data
    assert "system" in data
    assert "health" in data
    assert "usage" in data["cpu"]
    assert "percent" in data["memory"]
    assert "percent" in data["disk"]
    assert "uptime" in data["system"]
    assert 0 <= data["health"]["score"] <= 100


def test_cpu_endpoint(logged_in_client):
    response = logged_in_client.get("/api/cpu")
    assert response.status_code == 200
    data = response.get_json()
    assert "usage" in data
    assert "cores" in data
    assert "logical_cores" in data


def test_memory_endpoint(logged_in_client):
    response = logged_in_client.get("/api/memory")
    assert response.status_code == 200
    data = response.get_json()
    assert data["total"] > 0  # real RAM on the machine
    assert "used_h" in data


def test_disk_endpoint(logged_in_client):
    response = logged_in_client.get("/api/disk")
    assert response.status_code == 200
    data = response.get_json()
    assert isinstance(data["partitions"], list)


def test_network_endpoint(logged_in_client):
    response = logged_in_client.get("/api/network")
    assert response.status_code == 200
    data = response.get_json()
    assert "bytes_sent" in data
    assert "upload_rate" in data


def test_processes_endpoint(logged_in_client):
    response = logged_in_client.get("/api/processes")
    assert response.status_code == 200
    data = response.get_json()
    assert isinstance(data["processes"], list)
    assert "count" in data
    # Each process has the expected fields.
    for proc in data["processes"][:3]:
        assert "pid" in proc
        assert "name" in proc
        assert "cpu_percent" in proc
        assert "memory_percent" in proc
        assert "status" in proc


def test_metrics_endpoint_returns_stored_rows(app, logged_in_client):
    with app.app_context():
        db.session.add(
            SystemMetric(cpu_usage=12.5, ram_usage=40.0, disk_usage=55.0,
                         network_sent=100, network_received=200)
        )
        db.session.add(
            SystemMetric(cpu_usage=20.0, ram_usage=45.0, disk_usage=56.0,
                         network_sent=200, network_received=400)
        )
        db.session.commit()

    response = logged_in_client.get("/api/metrics")
    assert response.status_code == 200
    data = response.get_json()
    assert data["count"] == 2
    # Ascending time order for chart consumption.
    assert data["metrics"][0]["cpu_usage"] == 12.5
    assert data["metrics"][1]["cpu_usage"] == 20.0


def test_metrics_limit_and_hours(app, logged_in_client):
    with app.app_context():
        for i in range(5):
            db.session.add(SystemMetric(cpu_usage=i, ram_usage=1, disk_usage=1))
        db.session.commit()

    response = logged_in_client.get("/api/metrics?limit=2")
    assert response.status_code == 200
    assert response.get_json()["count"] == 2

    response = logged_in_client.get("/api/metrics?hours=1")
    assert response.status_code == 200
    assert response.get_json()["count"] == 5


def test_logs_endpoint(app, logged_in_client):
    with app.app_context():
        db.session.add(SystemLog(level="INFO", message="hello", module="test"))
        db.session.add(SystemLog(level="WARNING", message="careful", module="test"))
        db.session.commit()

    response = logged_in_client.get("/api/logs")
    assert response.status_code == 200
    data = response.get_json()
    assert data["count"] == 2

    response = logged_in_client.get("/api/logs?level=WARNING")
    assert response.get_json()["count"] == 1


def test_settings_validation(logged_in_client):
    # Invalid values must be rejected with 400.
    response = logged_in_client.post(
        "/api/settings",
        json={"cpu_threshold": 500},
        content_type="application/json",
    )
    assert response.status_code == 400

    response = logged_in_client.post(
        "/api/settings",
        json={"monitoring_interval": -5},
        content_type="application/json",
    )
    assert response.status_code == 400

    # Valid values are accepted and persisted.
    response = logged_in_client.post(
        "/api/settings",
        json={"cpu_threshold": 70, "monitoring_interval": 3},
        content_type="application/json",
    )
    assert response.status_code == 200
    body = response.get_json()
    assert body["settings"]["CPU_THRESHOLD"] == 70.0
    assert body["settings"]["MONITORING_INTERVAL"] == 3.0


def test_unknown_api_route_returns_json_404(logged_in_client):
    response = logged_in_client.get("/api/does-not-exist")
    assert response.status_code == 404
    assert "error" in response.get_json()
