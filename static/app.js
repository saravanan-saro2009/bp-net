/* Offline vanilla JavaScript for BP-Net (zero external CDNs) */

document.addEventListener("DOMContentLoaded", () => {
  // 1. Mobile sidebar toggle
  const menuBtn = document.getElementById("menu-toggle");
  const sidebar = document.getElementById("sidebar");
  if (menuBtn && sidebar) {
    menuBtn.addEventListener("click", () => {
      sidebar.classList.toggle("open");
    });
  }

  // 2. Live BMI preview on the prediction form
  const heightInput = document.getElementById("height");
  const weightInput = document.getElementById("weight");
  const bmiBadge = document.getElementById("bmi-preview-value");

  function updateBmi() {
    if (!heightInput || !weightInput || !bmiBadge) return;
    const h = parseFloat(heightInput.value);
    const w = parseFloat(weightInput.value);
    if (h >= 120 && h <= 220 && w >= 30 && w <= 200) {
      const bmi = w / Math.pow(h / 100, 2);
      bmiBadge.textContent = bmi.toFixed(1);
    } else {
      bmiBadge.textContent = "--";
    }
  }

  if (heightInput && weightInput) {
    heightInput.addEventListener("input", updateBmi);
    weightInput.addEventListener("input", updateBmi);
    updateBmi();
  }

  // 3. Offline HTML5 Canvas History Chart
  const canvas = document.getElementById("bpHistoryChart");
  const dataEl = document.getElementById("bp-chart-data");
  if (canvas && dataEl) {
    try {
      const points = JSON.parse(dataEl.textContent || "[]");
      if (points.length > 0) {
        drawHistoryChart(canvas, points);
        window.addEventListener("resize", () => drawHistoryChart(canvas, points));
      }
    } catch (err) {
      console.error("Chart render skipped:", err);
    }
  }
});

function drawHistoryChart(canvas, points) {
  const ctx = canvas.getContext("2d");
  const dpr = window.devicePixelRatio || 1;
  const cssW = canvas.parentElement.clientWidth || 640;
  const cssH = 240;

  canvas.width = cssW * dpr;
  canvas.height = cssH * dpr;
  canvas.style.width = cssW + "px";
  canvas.style.height = cssH + "px";
  ctx.scale(dpr, dpr);

  const padL = 46;
  const padR = 20;
  const padT = 20;
  const padB = 38;
  const plotW = cssW - padL - padR;
  const plotH = cssH - padT - padB;

  ctx.clearRect(0, 0, cssW, cssH);

  // Determine Y bounds
  let minY = 50;
  let maxY = 190;
  points.forEach((p) => {
    [p.pred_sys, p.pred_dia, p.meas_sys, p.meas_dia].forEach((v) => {
      if (typeof v === "number") {
        if (v - 10 < minY) minY = Math.floor((v - 10) / 10) * 10;
        if (v + 10 > maxY) maxY = Math.ceil((v + 10) / 10) * 10;
      }
    });
  });

  const yPos = (val) => padT + ((maxY - val) / (maxY - minY)) * plotH;
  const xPos = (i) =>
    points.length === 1
      ? padL + plotW / 2
      : padL + (i / (points.length - 1)) * plotW;

  // Grid lines
  ctx.font = "11px system-ui, sans-serif";
  ctx.strokeStyle = "#e2e8f0";
  ctx.fillStyle = "#64748b";
  ctx.lineWidth = 1;

  for (let val = minY; val <= maxY; val += 20) {
    const y = yPos(val);
    ctx.beginPath();
    ctx.moveTo(padL, y);
    ctx.lineTo(cssW - padR, y);
    ctx.stroke();
    ctx.textAlign = "right";
    ctx.fillText(String(val), padL - 8, y + 4);
  }

  // Reference line at 140 (Grade 1 systolic threshold)
  if (140 >= minY && 140 <= maxY) {
    const y140 = yPos(140);
    ctx.save();
    ctx.setLineDash([5, 4]);
    ctx.strokeStyle = "#fca5a5";
    ctx.beginPath();
    ctx.moveTo(padL, y140);
    ctx.lineTo(cssW - padR, y140);
    ctx.stroke();
    ctx.restore();
  }

  // Helper to draw a series
  function drawSeries(key, color, dashed) {
    ctx.save();
    ctx.strokeStyle = color;
    ctx.fillStyle = color;
    ctx.lineWidth = 2.5;
    if (dashed) ctx.setLineDash([5, 4]);

    let started = false;
    ctx.beginPath();
    points.forEach((p, i) => {
      const v = p[key];
      if (typeof v === "number") {
        const x = xPos(i);
        const y = yPos(v);
        if (!started) {
          ctx.moveTo(x, y);
          started = true;
        } else {
          ctx.lineTo(x, y);
        }
      }
    });
    if (started) ctx.stroke();
    ctx.setLineDash([]);

    points.forEach((p, i) => {
      const v = p[key];
      if (typeof v === "number") {
        const x = xPos(i);
        const y = yPos(v);
        ctx.beginPath();
        ctx.arc(x, y, 4, 0, Math.PI * 2);
        ctx.fill();
      }
    });
    ctx.restore();
  }

  drawSeries("pred_sys", "#0f4c5c", false);
  drawSeries("pred_dia", "#0d9488", false);
  drawSeries("meas_sys", "#dc2626", true);

  // X labels (show up to ~6 evenly spaced)
  ctx.fillStyle = "#64748b";
  ctx.textAlign = "center";
  const step = Math.max(1, Math.ceil(points.length / 6));
  points.forEach((p, i) => {
    if (i % step === 0 || i === points.length - 1) {
      ctx.fillText(p.label, xPos(i), cssH - 12);
    }
  });
}
