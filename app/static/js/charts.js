/* ==========================================================================
   Chart.js helper functions shared across pages.
   ========================================================================== */

"use strict";

/** Default line chart styling used for time-series metrics. */
function makeLineChart(canvasId, labels, datasets, options) {
  const ctx = document.getElementById(canvasId);
  if (!ctx) return null;
  if (Chart.getChart(canvasId)) Chart.getChart(canvasId).destroy();

  return new Chart(ctx, {
    type: "line",
    data: { labels, datasets },
    options: Object.assign({
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },
      plugins: { legend: { position: "top" } },
      scales: {
        y: { beginAtZero: true, max: 100 },
        x: { ticks: { maxTicksLimit: 8 } }
      }
    }, options || {}),
  });
}

/** Build a Chart.js line dataset. */
function lineDataset(label, data, color, fill) {
  return {
    label,
    data,
    fill: fill !== false,
    borderColor: color,
    backgroundColor: color + "33",
    tension: 0.3,
    borderWidth: 2,
    pointRadius: 0,
  };
}

/** Build a Chart.js doughnut dataset (for usage rings). */
function doughnutDataset(value, color) {
  return {
    labels: ["Used", "Free"],
    datasets: [{
      data: [Math.max(0, Math.min(100, value)), Math.max(0, 100 - Math.max(0, Math.min(100, value)))],
      backgroundColor: [color, "#e2e8f0"],
      borderWidth: 0,
    }],
  };
}

function doughnutOptions(canvasId, centerLabel) {
  return {
    responsive: true,
    maintainAspectRatio: false,
    cutout: "70%",
    plugins: {
      legend: { display: false },
      tooltip: { callbacks: { label: (ctx) => ` ${ctx.label}: ${ctx.parsed}%` } },
    },
    animation: { animateRotate: true },
  };
}
