/* ==========================================================================
   Dashboard page: live refresh of KPI cards, charts, health, alerts, logs.
   ========================================================================== */

"use strict";

const REFRESH_MS = 5000;
const HISTORY_POINTS = 60;

const kpi = {
  cpu: document.getElementById("kpi-cpu"),
  ram: document.getElementById("kpi-ram"),
  disk: document.getElementById("kpi-disk"),
  net: document.getElementById("kpi-net"),
};

const gaugeEls = {
  cpu: document.getElementById("gauge-cpu"),
  ram: document.getElementById("gauge-ram"),
  disk: document.getElementById("gauge-disk"),
};

async function refreshDashboard() {
  try {
    const data = await apiFetch("/api/system");

    // --- KPI cards ---
    animateValue(kpi.cpu, data.cpu.usage, 1, "%");
    animateValue(kpi.ram, data.memory.percent, 1, "%");
    animateValue(kpi.disk, data.disk.percent, 1, "%");

    setGauge(gaugeEls.cpu, data.cpu.usage);
    setGauge(gaugeEls.ram, data.memory.percent);
    setGauge(gaugeEls.disk, data.disk.percent);

    document.getElementById("cpu-cores").textContent =
      `${data.cpu.logical_cores} logical cores`;
    document.getElementById("cpu-freq").textContent =
      data.cpu.frequency ? `${data.cpu.frequency} MHz` : "—";

    document.getElementById("ram-used").textContent = `${data.memory.used_h} used`;
    document.getElementById("ram-total").textContent = `of ${data.memory.total_h}`;

    document.getElementById("disk-free").textContent = `${data.disk.free_h} free`;
    document.getElementById("disk-total").textContent = `of ${data.disk.total_h}`;

    // Network: show download rate as the headline value.
    const downRate = data.network.download_rate || 0;
    kpi.net.textContent = formatRate(downRate);
    document.getElementById("net-down").textContent = formatRate(data.network.download_rate);
    document.getElementById("net-up").textContent = formatRate(data.network.upload_rate);
    document.getElementById("net-total").textContent =
      `⬇ ${formatBytes(data.network.bytes_received)} · ⬆ ${formatBytes(data.network.bytes_sent)}`;

    document.getElementById("uptime").textContent = `up ${data.system.uptime}`;

    // --- Health ---
    const health = data.health;
    document.getElementById("health-score").textContent = health.score;
    const statusEl = document.getElementById("health-status");
    statusEl.textContent = health.status;
    const banner = document.getElementById("health-banner");
    banner.textContent = `System health: ${health.score}/100 · ${health.status}`;
    banner.className = "health-badge " + healthClass(health.score);

    // --- Last updated ---
    document.getElementById("last-updated").textContent =
      "Last updated: " + formatTime(data.last_updated, true);

  } catch (err) {
    console.error("Dashboard refresh failed:", err.message);
  }
}

function healthClass(score) {
  if (score >= 90) return "badge-green";
  if (score >= 75) return "badge-info";
  if (score >= 50) return "badge-warning";
  return "badge-critical";
}

/* ---------------- History charts ---------------- */

let chartsReady = false;

async function refreshCharts() {
  try {
    const data = await apiFetch(`/api/metrics?limit=${HISTORY_POINTS}`);
    const rows = data.metrics || [];

    const labels = rows.map((r) => formatTime(r.timestamp));
    const cpu = rows.map((r) => r.cpu_usage);
    const ram = rows.map((r) => r.ram_usage);
    const disk = rows.map((r) => r.disk_usage);
    const down = rows.map((r, i) => (i > 0 ? r.network_received - rows[i - 1].network_received : 0));
    const up = rows.map((r, i) => (i > 0 ? r.network_sent - rows[i - 1].network_sent : 0));
    const stepSec = Math.max((rows.length > 1 ? (new Date(rows[1].timestamp) - new Date(rows[0].timestamp)) : 5000) / 1000, 1);
    const downRate = down.map((b) => Math.max(0, b) / stepSec);
    const upRate = up.map((b) => Math.max(0, b) / stepSec);

    makeLineChart("chart-cpu", labels, [
      lineDataset("CPU %", cpu, "#2563eb"),
    ]);
    makeLineChart("chart-ram", labels, [
      lineDataset("RAM %", ram, "#16a34a"),
    ]);
    makeLineChart("chart-disk", labels, [
      lineDataset("Disk %", disk, "#d97706"),
    ]);
    makeLineChart("chart-net", labels, [
      lineDataset("Download B/s", downRate, "#2563eb", false),
      lineDataset("Upload B/s", upRate, "#9333ea", false),
    ]);
    chartsReady = true;
  } catch (err) {
    console.error("Chart refresh failed:", err.message);
  }
}

/* ---------------- Recent alerts & logs ---------------- */

async function refreshRecent() {
  try {
    const alerts = await apiFetch("/api/alerts?limit=5");
    const rows = alerts.alerts || [];
    const box = document.getElementById("recent-alerts");
    if (!rows.length) {
      box.innerHTML = '<div class="placeholder-row">No alerts recorded.</div>';
    } else {
      box.innerHTML = `
        <table>
          <thead><tr><th>Time</th><th>Metric</th><th>Value</th><th>Severity</th></tr></thead>
          <tbody>
            ${rows.map((a) => `
              <tr>
                <td>${formatTime(a.timestamp)}</td>
                <td>${escapeHtml(a.metric).toUpperCase()}</td>
                <td>${a.value}%</td>
                <td>${severityBadge(a.severity)}</td>
              </tr>`).join("")}
          </tbody>
        </table>`;
    }

    const logs = await apiFetch("/api/logs?limit=5");
    const logRows = logs.logs || [];
    const logBox = document.getElementById("recent-logs");
    if (!logRows.length) {
      logBox.innerHTML = '<div class="placeholder-row">No log entries yet.</div>';
    } else {
      logBox.innerHTML = `
        <table>
          <thead><tr><th>Time</th><th>Level</th><th>Module</th><th>Message</th></tr></thead>
          <tbody>
            ${logRows.map((l) => `
              <tr>
                <td>${formatTime(l.timestamp)}</td>
                <td>${severityBadge(l.level)}</td>
                <td>${escapeHtml(l.module)}</td>
                <td>${escapeHtml(l.message)}</td>
              </tr>`).join("")}
          </tbody>
        </table>`;
    }
  } catch (err) {
    console.error("Recent panel refresh failed:", err.message);
  }
}

/* ---------------- Boot ---------------- */

document.addEventListener("DOMContentLoaded", () => {
  refreshDashboard();
  refreshCharts();
  refreshRecent();
  document.getElementById("btn-refresh").addEventListener("click", () => {
    refreshDashboard();
    refreshRecent();
  });
  setInterval(refreshDashboard, REFRESH_MS);
  setInterval(refreshRecent, REFRESH_MS * 2);
  setInterval(refreshCharts, REFRESH_MS * 2);
});
