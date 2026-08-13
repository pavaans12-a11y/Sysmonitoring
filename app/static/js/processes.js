/* ==========================================================================
   Processes page: search, sort and live refresh.
   ========================================================================== */

"use strict";

const REFRESH_MS = 5000;
let debounceTimer = null;

function renderProcesses(data) {
  const tbody = document.getElementById("process-body");
  const procs = data.processes || [];

  document.getElementById("proc-meta").textContent =
    `Showing ${procs.length} of ${data.total_processes ?? procs.length} processes`;

  if (!procs.length) {
    tbody.innerHTML = '<tr><td colspan="6" class="placeholder-row">No processes matched.</td></tr>';
    return;
  }

  tbody.innerHTML = procs.map((p) => `
    <tr>
      <td class="mono">${p.pid}</td>
      <td>${escapeHtml(p.name)}</td>
      <td>
        <span class="mono">${p.cpu_percent}%</span>
        <div class="gauge gauge-${p.cpu_percent >= 90 ? "red" : p.cpu_percent >= 75 ? "amber" : "green"}">
          <div style="width:${Math.min(p.cpu_percent, 100)}%"></div>
        </div>
      </td>
      <td class="mono">${p.memory_percent}%</td>
      <td>${escapeHtml(p.status)}</td>
      <td>${escapeHtml(p.username)}</td>
    </tr>`).join("");
}

async function refreshProcesses(record) {
  const params = new URLSearchParams({
    sort_by: document.getElementById("sort-by").value,
    limit: 200,
    record: record ? "true" : "false",
  });
  const search = document.getElementById("search").value.trim();
  if (search) params.set("search", search);

  try {
    const data = await apiFetch(`/api/processes?${params.toString()}`);
    renderProcesses(data);
  } catch (err) {
    console.error("Process refresh failed:", err.message);
  }
}

document.addEventListener("DOMContentLoaded", () => {
  // First load records a snapshot; subsequent polls just refresh.
  refreshProcesses(true);
  document.getElementById("btn-refresh").addEventListener("click", () => refreshProcesses(true));
  document.getElementById("sort-by").addEventListener("change", () => refreshProcesses(false));
  document.getElementById("search").addEventListener("input", () => {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(() => refreshProcesses(false), 300);
  });
  setInterval(() => refreshProcesses(false), REFRESH_MS);
});
