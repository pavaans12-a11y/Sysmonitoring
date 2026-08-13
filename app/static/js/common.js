/* ==========================================================================
   Common helpers shared across all dashboard pages.
   ========================================================================== */

"use strict";

/** Fetch a JSON endpoint and throw on non-OK responses. */
async function apiFetch(url, options) {
  const res = await fetch(url, options);
  if (res.status === 401) {
    window.location.href = "/login";
    throw new Error("Unauthorized");
  }
  let data = null;
  try { data = await res.json(); } catch (_e) { /* empty body */ }
  if (!res.ok) {
    const message = data && data.error ? data.error : `Request failed (${res.status})`;
    throw new Error(message);
  }
  return data;
}

/** Format bytes as KB/MB/GB. */
function formatBytes(bytes) {
  if (bytes === null || bytes === undefined || isNaN(bytes)) return "0 B";
  bytes = Math.max(0, Number(bytes));
  const units = ["B", "KB", "MB", "GB", "TB"];
  let i = 0;
  let value = bytes;
  while (value >= 1024 && i < units.length - 1) { value /= 1024; i++; }
  return i === 0 ? `${value} ${units[i]}` : `${value.toFixed(2)} ${units[i]}`;
}

/** Format bytes per second. */
function formatRate(bytes) {
  return formatBytes(bytes) + "/s";
}

/** Format an ISO timestamp into a readable local string. */
function formatTime(iso, withDate) {
  if (!iso) return "—";
  const d = new Date(iso);
  if (isNaN(d.getTime())) return iso;
  const opts = withDate
    ? { year: "numeric", month: "short", day: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit" }
    : { hour: "2-digit", minute: "2-digit", second: "2-digit" };
  return d.toLocaleString(undefined, opts);
}

/** Colour for a usage percentage. */
function usageColor(pct) {
  pct = Number(pct) || 0;
  if (pct >= 90) return "#dc2626";
  if (pct >= 75) return "#d97706";
  return "#16a34a";
}

/** Set a progress bar (<div>) to a given percentage. */
function setGauge(el, pct) {
  if (!el) return;
  pct = Math.max(0, Math.min(100, Number(pct) || 0));
  el.style.width = pct + "%";
  const bar = el.closest(".gauge");
  if (bar) {
    bar.classList.remove("gauge-green", "gauge-amber", "gauge-red");
    if (pct >= 90) bar.classList.add("gauge-red");
    else if (pct >= 75) bar.classList.add("gauge-amber");
    else bar.classList.add("gauge-green");
  }
}

/** Escape HTML to avoid injection from raw values. */
function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

/** Update the topbar clock. */
function startClock() {
  const el = document.getElementById("topbar-clock");
  if (!el) return;
  const tick = () => { el.textContent = new Date().toLocaleString(); };
  tick();
  setInterval(tick, 1000);
}
document.addEventListener("DOMContentLoaded", startClock);

/** Colour/class helpers for severity and status badges. */
function severityBadge(severity) {
  const s = (severity || "INFO").toUpperCase();
  const cls = s === "CRITICAL" ? "badge-critical" : s === "WARNING" ? "badge-warning" : "badge-info";
  return `<span class="badge ${cls}">${s}</span>`;
}

function statusBadge(status) {
  const s = (status || "open").toLowerCase();
  const cls = s === "acknowledged" ? "badge-ack" : s === "resolved" ? "badge-resolved" : "badge-open";
  return `<span class="badge ${cls}">${s}</span>`;
}

/** Simple count-up animation for KPI cards. */
function animateValue(el, target, decimals, suffix) {
  if (!el) return;
  decimals = decimals || 0;
  suffix = suffix || "";
  const start = performance.now();
  const duration = 500;
  const from = Number(el.dataset.value || 0);
  const step = (now) => {
    const t = Math.min((now - start) / duration, 1);
    const eased = 1 - Math.pow(1 - t, 3);
    const value = from + (target - from) * eased;
    el.textContent = value.toFixed(decimals) + suffix;
    if (t < 1) requestAnimationFrame(step);
    else el.dataset.value = target;
  };
  requestAnimationFrame(step);
}
