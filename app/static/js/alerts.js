/* ==========================================================================
   Alerts page: filtering, listing and acknowledging alerts.
   ========================================================================== */

"use strict";

const REFRESH_MS = 5000;

async function refreshAlerts() {
  const params = new URLSearchParams({ limit: "200" });
  const severity = document.getElementById("severity-filter").value;
  const status = document.getElementById("status-filter").value;
  if (severity) params.set("severity", severity);
  if (status) params.set("status", status);

  try {
    const data = await apiFetch(`/api/alerts?${params.toString()}`);
    const rows = data.alerts || [];
    document.getElementById("alerts-meta").textContent = `${rows.length} alerts`;

    const tbody = document.getElementById("alerts-body");
    if (!rows.length) {
      tbody.innerHTML = '<tr><td colspan="8" class="placeholder-row">No alerts match these filters.</td></tr>';
      return;
    }

    tbody.innerHTML = rows.map((a) => `
      <tr>
        <td>${formatTime(a.timestamp, true)}</td>
        <td><strong>${escapeHtml(a.metric).toUpperCase()}</strong></td>
        <td class="mono">${a.value}%</td>
        <td class="mono">${a.threshold}%</td>
        <td>${severityBadge(a.severity)}</td>
        <td>${escapeHtml(a.message)}</td>
        <td>${statusBadge(a.status)}</td>
        <td>${a.status === "open"
          ? `<button class="btn btn-sm" data-ack="${a.id}">Acknowledge</button>`
          : ""}</td>
      </tr>`).join("");

    tbody.querySelectorAll("[data-ack]").forEach((btn) => {
      btn.addEventListener("click", () => acknowledgeAlert(Number(btn.dataset.ack), btn));
    });
  } catch (err) {
    console.error("Alerts refresh failed:", err.message);
  }
}

async function acknowledgeAlert(id, btn) {
  try {
    const data = await apiFetch(`/api/alerts/${id}/acknowledge`, { method: "POST" });
    btn.closest("tr").innerHTML =
      `<td colspan="8">Alert ${data.alert.id} marked as acknowledged.</td>`;
    setTimeout(refreshAlerts, 800);
  } catch (err) {
    alert("Could not acknowledge alert: " + err.message);
  }
}

document.addEventListener("DOMContentLoaded", () => {
  refreshAlerts();
  document.getElementById("severity-filter").addEventListener("change", refreshAlerts);
  document.getElementById("status-filter").addEventListener("change", refreshAlerts);
  document.getElementById("btn-refresh").addEventListener("click", refreshAlerts);
  setInterval(refreshAlerts, REFRESH_MS);
});
