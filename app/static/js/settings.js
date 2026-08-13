/* ==========================================================================
   Settings page: load and save thresholds / monitoring settings.
   ========================================================================== */

"use strict";

async function loadSettings() {
  try {
    const data = await apiFetch("/api/settings");
    document.getElementById("cpu_threshold").value = data.cpu_threshold;
    document.getElementById("ram_threshold").value = data.ram_threshold;
    document.getElementById("disk_threshold").value = data.disk_threshold;
    document.getElementById("monitoring_interval").value = data.monitoring_interval;
    document.getElementById("alert_cooldown").value = data.alert_cooldown;

    const status = document.getElementById("monitor-status");
    status.textContent = data.monitoring_enabled
      ? `Monitoring: running (every ${data.monitoring_interval}s)`
      : "Monitoring: stopped";
    status.className = "badge " + (data.monitoring_enabled ? "badge-green" : "badge-warning");
  } catch (err) {
    console.error("Load settings failed:", err.message);
  }
}

function showMessage(type, text) {
  const box = document.getElementById("settings-msg");
  box.innerHTML = `<div class="${type === "success" ? "form-success" : "form-error"}">${escapeHtml(text)}</div>`;
  setTimeout(() => { box.innerHTML = ""; }, 5000);
}

async function saveSettings(event) {
  event.preventDefault();
  const form = event.target;
  const payload = {};
  form.querySelectorAll("input").forEach((input) => {
    payload[input.name] = Number(input.value);
  });
  try {
    await apiFetch("/api/settings", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    showMessage("success", "Settings saved successfully.");
    loadSettings();
  } catch (err) {
    showMessage("error", err.message);
  }
}

document.addEventListener("DOMContentLoaded", () => {
  loadSettings();
  document.getElementById("thresholds-form").addEventListener("submit", saveSettings);
  document.getElementById("monitoring-form").addEventListener("submit", saveSettings);
});
