/* ==========================================================================
   Logs page: level filtering and live refresh.
   ========================================================================== */

"use strict";

const REFRESH_MS = 5000;

async function refreshLogs() {
  const params = new URLSearchParams({ limit: "300" });
  const level = document.getElementById("level-filter").value;
  if (level) params.set("level", level);

  try {
    const data = await apiFetch(`/api/logs?${params.toString()}`);
    const rows = data.logs || [];
    document.getElementById("logs-meta").textContent = `${rows.length} entries`;

    const tbody = document.getElementById("logs-body");
    if (!rows.length) {
      tbody.innerHTML = '<tr><td colspan="4" class="placeholder-row">No log entries yet.</td></tr>';
      return;
    }

    tbody.innerHTML = rows.map((l) => `
      <tr>
        <td>${formatTime(l.timestamp, true)}</td>
        <td>${severityBadge(l.level)}</td>
        <td>${escapeHtml(l.module)}</td>
        <td>${escapeHtml(l.message)}</td>
      </tr>`).join("");
  } catch (err) {
    console.error("Logs refresh failed:", err.message);
  }
}

document.addEventListener("DOMContentLoaded", () => {
  refreshLogs();
  document.getElementById("level-filter").addEventListener("change", refreshLogs);
  document.getElementById("btn-refresh").addEventListener("click", refreshLogs);
  setInterval(refreshLogs, REFRESH_MS);
});
