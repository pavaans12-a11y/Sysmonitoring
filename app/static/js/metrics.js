/* ==========================================================================
   Metrics History page.
   ========================================================================== */

"use strict";

const MAX_ROWS = 200;

async function refreshMetrics() {
  const hours = Number(document.getElementById("time-range").value);
  const params = new URLSearchParams({ limit: String(MAX_ROWS) });
  if (hours > 0) params.set("hours", String(hours));

  try {
    const data = await apiFetch(`/api/metrics?${params.toString()}`);
    const rows = data.metrics || [];

    document.getElementById("metrics-meta").textContent =
      `Showing ${rows.length} samples`;

    const labels = rows.map((r) => formatTime(r.timestamp, true));
    makeLineChart("chart-metrics-cpu", labels, [lineDataset("CPU %", rows.map((r) => r.cpu_usage), "#2563eb")], { scales: { y: { beginAtZero: true, max: 100 }, x: { ticks: { maxTicksLimit: 8 } } } });
    makeLineChart("chart-metrics-ram", labels, [lineDataset("RAM %", rows.map((r) => r.ram_usage), "#16a34a")], { scales: { y: { beginAtZero: true, max: 100 }, x: { ticks: { maxTicksLimit: 8 } } } });
    makeLineChart("chart-metrics-disk", labels, [lineDataset("Disk %", rows.map((r) => r.disk_usage), "#d97706")], { scales: { y: { beginAtZero: true, max: 100 }, x: { ticks: { maxTicksLimit: 8 } } } });
    makeLineChart("chart-metrics-net", labels, [
      lineDataset("Sent", rows.map((r) => r.network_sent), "#2563eb", false),
      lineDataset("Received", rows.map((r) => r.network_received), "#9333ea", false),
    ], { scales: { y: { ticks: { callback: (v) => formatBytes(v) } }, x: { ticks: { maxTicksLimit: 8 } } } });

    const tbody = document.getElementById("metrics-body");
    const rowsHtml = [...rows].reverse().map((r) => `
      <tr>
        <td>${formatTime(r.timestamp, true)}</td>
        <td>${r.cpu_usage}%</td>
        <td>${r.ram_usage}%</td>
        <td>${r.disk_usage}%</td>
        <td>${formatBytes(r.network_sent)}</td>
        <td>${formatBytes(r.network_received)}</td>
      </tr>`).join("");
    tbody.innerHTML = rowsHtml || '<tr><td colspan="6" class="placeholder-row">No data yet. The monitoring service will populate this automatically.</td></tr>';
  } catch (err) {
    console.error("Metrics refresh failed:", err.message);
  }
}

document.addEventListener("DOMContentLoaded", () => {
  refreshMetrics();
  document.getElementById("time-range").addEventListener("change", refreshMetrics);
  document.getElementById("btn-refresh").addEventListener("click", refreshMetrics);
});
