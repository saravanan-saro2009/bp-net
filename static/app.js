/* BP-Net offline JavaScript — Motion Primitives & UI Interactions (no external CDN) */

document.addEventListener("DOMContentLoaded", function () {
  var prefersReducedMotion =
    window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // 1. Live BMI calculation beside weight input (2 decimals to match report)
  var heightEl = document.getElementById("height");
  var weightEl = document.getElementById("weight");
  var bmiEl = document.getElementById("bmi-value");

  function updateBmi() {
    if (!heightEl || !weightEl || !bmiEl) return;
    var h = parseFloat(heightEl.value);
    var w = parseFloat(weightEl.value);
    if (h >= 120 && h <= 220 && w >= 30 && w <= 200) {
      bmiEl.textContent = (w / Math.pow(h / 100, 2)).toFixed(2);
    } else {
      bmiEl.textContent = "--";
    }
  }

  if (heightEl && weightEl) {
    heightEl.addEventListener("input", updateBmi);
    weightEl.addEventListener("input", updateBmi);
    updateBmi();
  }

  // 2. Magic UI style Number Ticker for the primary BP reading
  var readingEl = document.querySelector(".bp-reading[data-sys][data-dia]");
  if (readingEl && !prefersReducedMotion) {
    var sysTarget = parseFloat(readingEl.getAttribute("data-sys"));
    var diaTarget = parseFloat(readingEl.getAttribute("data-dia"));
    var sysSpan = readingEl.querySelector(".bp-num-sys");
    var diaSpan = readingEl.querySelector(".bp-num-dia");
    if (sysSpan && diaSpan && isFinite(sysTarget) && isFinite(diaTarget)) {
      var duration = 480;
      var start = performance.now();
      var origSys = sysSpan.textContent;
      var origDia = diaSpan.textContent;

      function tick(now) {
        var progress = Math.min(1, (now - start) / duration);
        var eased = 1 - Math.pow(1 - progress, 3);
        if (progress < 1) {
          sysSpan.textContent = (sysTarget * eased).toFixed(1);
          diaSpan.textContent = (diaTarget * eased).toFixed(1);
          requestAnimationFrame(tick);
        } else {
          sysSpan.textContent = origSys;
          diaSpan.textContent = origDia;
        }
      }
      requestAnimationFrame(tick);
    }
  }

  // 3. "About the model" dialog toggle (with Escape key support)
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
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && aboutModal.classList.contains("open")) {
        aboutModal.classList.remove("open");
      }
    });
  }

  // 4. History table date filter (client-side)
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

  // 5. Upgraded offline line chart on History page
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
  var cssH = 240;

  canvas.width = cssW * dpr;
  canvas.height = cssH * dpr;
  canvas.style.width = cssW + "px";
  canvas.style.height = cssH + "px";
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

  var padL = 44;
  var padR = 20;
  var padT = 18;
  var padB = 34;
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
  ctx.font = "500 11px Inter, Segoe UI, system-ui, sans-serif";
  ctx.strokeStyle = "#e2e8f0";
  ctx.fillStyle = "#64748b";
  ctx.lineWidth = 1;
  for (var v = minY; v <= maxY; v += 20) {
    var y = yPos(v);
    ctx.beginPath();
    ctx.moveTo(padL, y);
    ctx.lineTo(cssW - padR, y);
    ctx.stroke();
    ctx.textAlign = "right";
    ctx.fillText(String(v), padL - 8, y + 4);
  }

  // Baseline X axis
  ctx.strokeStyle = "#cbd5e1";
  ctx.beginPath();
  ctx.moveTo(padL, padT + plotH);
  ctx.lineTo(cssW - padR, padT + plotH);
  ctx.stroke();

  // Reference threshold line at 140 mmHg
  if (140 >= minY && 140 <= maxY) {
    ctx.save();
    ctx.setLineDash([5, 5]);
    ctx.strokeStyle = "rgba(185, 28, 28, 0.55)";
    ctx.lineWidth = 1.25;
    ctx.beginPath();
    ctx.moveTo(padL, yPos(140));
    ctx.lineTo(cssW - padR, yPos(140));
    ctx.stroke();
    ctx.fillStyle = "#b91c1c";
    ctx.textAlign = "right";
    ctx.font = "600 10px Inter, Segoe UI, system-ui, sans-serif";
    ctx.fillText("140 mmHg", cssW - padR, yPos(140) - 5);
    ctx.restore();
  }

  // Soft gradient area under Predicted Systolic
  var sysCoords = [];
  points.forEach(function (p, i) {
    if (typeof p.pred_sys === "number") {
      sysCoords.push({ x: xPos(i), y: yPos(p.pred_sys) });
    }
  });
  if (sysCoords.length >= 2) {
    var grad = ctx.createLinearGradient(0, padT, 0, padT + plotH);
    grad.addColorStop(0, "rgba(15, 76, 92, 0.16)");
    grad.addColorStop(1, "rgba(15, 76, 92, 0.0)");
    ctx.save();
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.moveTo(sysCoords[0].x, padT + plotH);
    sysCoords.forEach(function (pt) {
      ctx.lineTo(pt.x, pt.y);
    });
    ctx.lineTo(sysCoords[sysCoords.length - 1].x, padT + plotH);
    ctx.closePath();
    ctx.fill();
    ctx.restore();
  }

  function plotSeries(key, color, dashed) {
    ctx.save();
    ctx.strokeStyle = color;
    ctx.fillStyle = color;
    ctx.lineWidth = 2.25;
    ctx.lineJoin = "round";
    ctx.lineCap = "round";
    if (dashed) ctx.setLineDash([5, 4]);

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

    // Halo dots
    points.forEach(function (p, i) {
      var val = p[key];
      if (typeof val === "number") {
        ctx.beginPath();
        ctx.arc(xPos(i), yPos(val), 4.5, 0, Math.PI * 2);
        ctx.fillStyle = "#ffffff";
        ctx.fill();
        ctx.lineWidth = 2;
        ctx.strokeStyle = color;
        ctx.stroke();
      }
    });
    ctx.restore();
  }

  plotSeries("pred_sys", "#0f4c5c", false);
  plotSeries("pred_dia", "#64748b", false);
  plotSeries("meas_sys", "#b91c1c", true);

  // X labels
  ctx.fillStyle = "#64748b";
  ctx.font = "500 11px Inter, Segoe UI, system-ui, sans-serif";
  ctx.textAlign = "center";
  var step = Math.max(1, Math.ceil(points.length / 6));
  points.forEach(function (p, i) {
    if (i % step === 0 || i === points.length - 1) {
      ctx.fillText(p.label, xPos(i), cssH - 12);
    }
  });
}
