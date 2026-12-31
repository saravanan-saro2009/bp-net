/* BP-Net minimal offline JavaScript (no external CDN) */

document.addEventListener("DOMContentLoaded", function () {
  // 1. Live BMI calculation beside weight input
  var heightEl = document.getElementById("height");
  var weightEl = document.getElementById("weight");
  var bmiEl = document.getElementById("bmi-value");

  function updateBmi() {
    if (!heightEl || !weightEl || !bmiEl) return;
    var h = parseFloat(heightEl.value);
    var w = parseFloat(weightEl.value);
    if (h >= 120 && h <= 220 && w >= 30 && w <= 200) {
      bmiEl.textContent = (w / Math.pow(h / 100, 2)).toFixed(1);
    } else {
      bmiEl.textContent = "--";
    }
  }

  if (heightEl && weightEl) {
    heightEl.addEventListener("input", updateBmi);
    weightEl.addEventListener("input", updateBmi);
    updateBmi();
  }

  // 2. "About the model" dialog toggle (keeps backend routes unchanged)
  var aboutLinks = document.querySelectorAll("[data-open-about]");
  var aboutModal = document.getElementById("about-model-modal");
  var aboutClose = document.getElementById("about-model-close");

  aboutLinks.forEach(function (link) {
    link.addEventListener("click", function (e) {
      if (!aboutModal) return;
      e.preventDefault();
      aboutModal.classList.add("open");
    });
  });

  if (aboutClose && aboutModal) {
    aboutClose.addEventListener("click", function () {
      aboutModal.classList.remove("open");
    });
    aboutModal.addEventListener("click", function (e) {
      if (e.target === aboutModal) {
        aboutModal.classList.remove("open");
      }
    });
  }

  // 3. History table date filter (client-side)
  var fromInput = document.getElementById("filter-from");
  var toInput = document.getElementById("filter-to");
  var clearBtn = document.getElementById("filter-clear");
  var countEl = document.getElementById("history-count");
  var historyRows = document.querySelectorAll("tr[data-date]");

  function applyDateFilter() {
    if (!historyRows.length) return;
    var fromVal = fromInput ? fromInput.value : "";
    var toVal = toInput ? toInput.value : "";
    var visible = 0;

    historyRows.forEach(function (row) {
      var rowDate = row.getAttribute("data-date") || ""; // YYYY-MM-DD
      var show = true;
      if (fromVal && rowDate < fromVal) show = false;
      if (toVal && rowDate > toVal) show = false;
      row.style.display = show ? "" : "none";
      if (show) visible += 1;
    });

    if (countEl) countEl.textContent = String(visible);
  }

  if (fromInput) fromInput.addEventListener("change", applyDateFilter);
  if (toInput) toInput.addEventListener("change", applyDateFilter);
  if (clearBtn) {
    clearBtn.addEventListener("click", function () {
      if (fromInput) fromInput.value = "";
      if (toInput) toInput.value = "";
      applyDateFilter();
    });
  }

  // 4. Simple offline line chart on History page
  var canvas = document.getElementById("bpHistoryChart");
  var dataEl = document.getElementById("bp-chart-data");
  if (canvas && dataEl) {
    try {
      var points = JSON.parse(dataEl.textContent || "[]");
      if (points.length > 0) {
        drawSimpleLineChart(canvas, points);
        window.addEventListener("resize", function () {
          drawSimpleLineChart(canvas, points);
        });
      }
    } catch (err) {
      // Ignore invalid chart JSON silently
    }
  }
});

function drawSimpleLineChart(canvas, points) {
  var ctx = canvas.getContext("2d");
  var dpr = window.devicePixelRatio || 1;
  var cssW = canvas.parentElement.clientWidth || 640;
  var cssH = 220;

  canvas.width = cssW * dpr;
  canvas.height = cssH * dpr;
  canvas.style.width = cssW + "px";
  canvas.style.height = cssH + "px";
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

  var padL = 42;
  var padR = 16;
  var padT = 16;
  var padB = 32;
  var plotW = Math.max(40, cssW - padL - padR);
  var plotH = Math.max(40, cssH - padT - padB);

  ctx.clearRect(0, 0, cssW, cssH);

  var minY = 50;
  var maxY = 180;
  points.forEach(function (p) {
    [p.pred_sys, p.pred_dia, p.meas_sys, p.meas_dia].forEach(function (v) {
      if (typeof v === "number") {
        if (v - 10 < minY) minY = Math.floor((v - 10) / 10) * 10;
        if (v + 10 > maxY) maxY = Math.ceil((v + 10) / 10) * 10;
      }
    });
  });

  function yPos(val) {
    return padT + ((maxY - val) / (maxY - minY)) * plotH;
  }

  function xPos(i) {
    return points.length === 1
      ? padL + plotW / 2
      : padL + (i / (points.length - 1)) * plotW;
  }

  // Horizontal grid lines & Y labels
  ctx.font = "11px Segoe UI, Arial, sans-serif";
  ctx.strokeStyle = "#e5e7eb";
  ctx.fillStyle = "#4b5563";
  ctx.lineWidth = 1;
  for (var v = minY; v <= maxY; v += 20) {
    var y = yPos(v);
    ctx.beginPath();
    ctx.moveTo(padL, y);
    ctx.lineTo(cssW - padR, y);
    ctx.stroke();
    ctx.textAlign = "right";
    ctx.fillText(String(v), padL - 6, y + 4);
  }

  // Axes
  ctx.strokeStyle = "#9ca3af";
  ctx.beginPath();
  ctx.moveTo(padL, padT);
  ctx.lineTo(padL, padT + plotH);
  ctx.lineTo(cssW - padR, padT + plotH);
  ctx.stroke();

  // Reference line at 140 mmHg
  if (140 >= minY && 140 <= maxY) {
    ctx.save();
    ctx.setLineDash([4, 4]);
    ctx.strokeStyle = "#b91c1c";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(padL, yPos(140));
    ctx.lineTo(cssW - padR, yPos(140));
    ctx.stroke();
    ctx.restore();
  }

  function plotSeries(key, color, dashed) {
    ctx.save();
    ctx.strokeStyle = color;
    ctx.fillStyle = color;
    ctx.lineWidth = 2;
    if (dashed) ctx.setLineDash([4, 4]);

    var started = false;
    ctx.beginPath();
    points.forEach(function (p, i) {
      var val = p[key];
      if (typeof val === "number") {
        if (!started) {
          ctx.moveTo(xPos(i), yPos(val));
          started = true;
        } else {
          ctx.lineTo(xPos(i), yPos(val));
        }
      }
    });
    if (started) ctx.stroke();
    ctx.setLineDash([]);

    points.forEach(function (p, i) {
      var val = p[key];
      if (typeof val === "number") {
        ctx.beginPath();
        ctx.arc(xPos(i), yPos(val), 3, 0, Math.PI * 2);
        ctx.fill();
      }
    });
    ctx.restore();
  }

  plotSeries("pred_sys", "#1e4e79", false);
  plotSeries("pred_dia", "#4b5563", false);
  plotSeries("meas_sys", "#b91c1c", true);

  // X labels
  ctx.fillStyle = "#4b5563";
  ctx.textAlign = "center";
  var step = Math.max(1, Math.ceil(points.length / 6));
  points.forEach(function (p, i) {
    if (i % step === 0 || i === points.length - 1) {
      ctx.fillText(p.label, xPos(i), cssH - 10);
    }
  });
}
