"""Monitoring service.

Runs in a background daemon thread (so it never blocks the Flask web
application). Every cycle it:

    1. Collects real CPU / RAM / disk / network information.
    2. Stores a SystemMetric row in the database.
    3. Checks configured thresholds and creates alerts.
    4. Writes events to the monitoring log file.
"""

import logging
import threading
import time
from datetime import datetime, timezone

from app.extensions import db
from app.models.metric import SystemMetric
from app.services import disk_monitor, memory_monitor, network_monitor
from app.services import cpu_monitor as cpu_service
from app.services import process_monitor as process_service
from app.services.alert_service import check_thresholds, prune_alerts
from app.services.helpers import seconds_to_uptime
from app.services.log_service import add_system_log, prune_system_logs
from app.services.settings_service import get_all_settings

_CPU_SAMPLE_SECONDS = 0.5

logger = logging.getLogger("monitoring")


class MonitoringService:
    """Background thread that collects and stores system metrics."""

    def __init__(self, app):
        self.app = app
        self._stop_event = threading.Event()
        self._thread = None
        self._cycles = 0

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------
    def start(self):
        """Start the monitoring thread (no-op if disabled or already running)."""
        if not self.app.config.get("MONITORING_ENABLED", True):
            logger.info("Monitoring is disabled (MONITORING_ENABLED=false)")
            return
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._run, name="monitoring-service", daemon=True
        )
        self._thread.start()
        logger.info("Monitoring service started")
        add_system_log(self.app, "INFO", "Monitoring service started", "monitoring")

    def stop(self, timeout=5):
        """Ask the thread to stop and wait briefly for it to finish."""
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=timeout)
        logger.info("Monitoring service stopped")
        add_system_log(self.app, "INFO", "Monitoring service stopped", "monitoring")

    def is_running(self):
        return bool(self._thread and self._thread.is_alive())

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------
    def _run(self):
        """Main loop: collect a cycle, then sleep for the interval."""
        first_cycle = True
        while not self._stop_event.is_set():
            cycle_start = time.time()
            try:
                self._run_cycle(first_cycle)
                first_cycle = False
            except Exception as exc:  # noqa: BLE001 - never kill the loop
                logger.exception("Monitoring cycle failed: %s", exc)
            interval = self._current_interval()
            elapsed = time.time() - cycle_start
            self._stop_event.wait(max(interval - elapsed, 0.1))

    def _run_cycle(self, first_cycle):
        """Collect one snapshot, store it and check thresholds."""
        self._cycles += 1

        # 1. Collect live information.
        cpu = cpu_service.measure_usage(interval=_CPU_SAMPLE_SECONDS)
        memory = memory_monitor.get_memory_info()
        disk = disk_monitor.get_disk_info()
        network = network_monitor.get_network_info()

        # 2. Persist the metric row.
        metric = SystemMetric(
            cpu_usage=round(cpu, 2),
            ram_usage=round(memory["percent"], 2),
            disk_usage=round(disk["percent"], 2),
            network_sent=int(network["bytes_sent"]),
            network_received=int(network["bytes_received"]),
        )
        db.session.add(metric)
        db.session.commit()

        # 3. Threshold check / alerts.
        settings = get_all_settings()
        cooldown = int(float(settings.get("ALERT_COOLDOWN", 300)))
        created = check_thresholds(
            self.app,
            cpu=cpu,
            ram=memory["percent"],
            disk=disk["percent"],
            thresholds=settings,
            cooldown=cooldown,
        )

        # 4. Logging (file + database for important events).
        logger.info(
            "Cycle %d | CPU %.1f%% | RAM %.1f%% | Disk %.1f%% | "
            "Up %s | Down %s",
            self._cycles,
            cpu,
            memory["percent"],
            disk["percent"],
            network["upload_rate_h"],
            network["download_rate_h"],
        )
        for alert in created:
            logger.warning(
                "ALERT [%s] %s usage %.1f%% > threshold %.1f%%",
                alert["severity"],
                alert["metric"].upper(),
                alert["value"],
                alert["threshold"],
            )
            add_system_log(
                self.app, alert["severity"], alert["message"], "alerts"
            )

        # Prune old rows occasionally so the database stays small.
        if self._cycles % 100 == 0:
            prune_system_logs(self.app)
            prune_alerts(self.app)

    def _current_interval(self):
        """Read the configured interval from the database (fallback to config)."""
        try:
            with self.app.app_context():
                settings = get_all_settings()
                value = float(settings.get("MONITORING_INTERVAL", 5))
            return max(float(value), 1.0)
        except Exception:
            return float(self.app.config.get("MONITORING_INTERVAL", 5))
