/* ==========================================================================
   System Info page.
   ========================================================================== */

"use strict";

function infoRow(label, value) {
  return `<div class="info-item"><span class="k">${escapeHtml(label)}</span><span class="v">${escapeHtml(value)}</span></div>`;
}

function renderOverview(system) {
  const rows = [
    ["Hostname", system.hostname],
    ["Operating System", system.system],
    ["OS Release", system.release],
    ["OS Version", system.os_version],
    ["Architecture", system.architecture],
    ["Processor", system.processor],
    ["Python", `${system.python_implementation} ${system.python_version}`],
    ["Boot Time", system.boot_time ? formatTime(system.boot_time, true) : "—"],
    ["Uptime", system.uptime],
  ];
  document.getElementById("overview-list").innerHTML = rows.map(([k, v]) => infoRow(k, v)).join("");
}

function renderCpu(cpu) {
  const perCore = (cpu.per_core || []).map((v, i) => v.toFixed(0) + "%").join(", ");
  const rows = [
    ["Usage", `${cpu.usage}%`],
    ["Physical Cores", cpu.cores],
    ["Logical Cores", cpu.logical_cores],
    ["Current Frequency", cpu.frequency ? `${cpu.frequency} MHz` : "Not available"],
    ["Max Frequency", cpu.max_frequency ? `${cpu.max_frequency} MHz` : "Not available"],
    ["Per-Core Usage", perCore || "Not available"],
  ];
  document.getElementById("cpu-list").innerHTML = rows.map(([k, v]) => infoRow(k, v)).join("");
}

function renderMemory(mem) {
  const rows = [
    ["Total", mem.total_h],
    ["Used", mem.used_h],
    ["Available", mem.available_h],
    ["Free", mem.free_h],
    ["Usage", `${mem.percent}%`],
  ];
  document.getElementById("mem-list").innerHTML = rows.map(([k, v]) => infoRow(k, v)).join("");
}

function renderDisk(disk) {
  const rows = [
    ["Total", disk.total_h],
    ["Used", disk.used_h],
    ["Free", disk.free_h],
    ["Usage", `${disk.percent}%`],
  ];
  document.getElementById("disk-list").innerHTML = rows.map(([k, v]) => infoRow(k, v)).join("");
}

function renderNetwork(net) {
  const rows = [
    ["Bytes Sent", net.sent_h],
    ["Bytes Received", net.received_h],
    ["Packets Sent", net.packets_sent],
    ["Packets Received", net.packets_received],
    ["Errors", net.errors],
    ["Upload Rate", net.upload_rate_h],
    ["Download Rate", net.download_rate_h],
  ];
  document.getElementById("net-list").innerHTML = rows.map(([k, v]) => infoRow(k, v)).join("");

  const ifaces = net.interfaces || [];
  const box = document.getElementById("net-interfaces");
  if (!ifaces.length) {
    box.innerHTML = '<div class="placeholder-row">No interface information available.</div>';
    return;
  }
  box.innerHTML = `
    <table>
      <thead><tr><th>Interface</th><th>Sent</th><th>Received</th><th>Packets Sent</th><th>Packets Received</th></tr></thead>
      <tbody>
        ${ifaces.map((i) => `
          <tr>
            <td>${escapeHtml(i.name)}</td>
            <td>${escapeHtml(i.sent_h)}</td>
            <td>${escapeHtml(i.received_h)}</td>
            <td>${i.packets_sent}</td>
            <td>${i.packets_received}</td>
          </tr>`).join("")}
      </tbody>
    </table>`;
}

async function refreshInfo() {
  try {
    const data = await apiFetch("/api/system");
    renderOverview(data.system);
    renderCpu(data.cpu);
    renderMemory(data.memory);
    renderDisk(data.disk);
    renderNetwork(data.network);
    document.getElementById("info-last-updated").textContent =
      "Last updated: " + formatTime(data.last_updated, true);
  } catch (err) {
    console.error("System info refresh failed:", err.message);
  }
}

document.addEventListener("DOMContentLoaded", () => {
  refreshInfo();
  document.getElementById("btn-refresh").addEventListener("click", refreshInfo);
});
