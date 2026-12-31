/* ==========================================================================
   BP-Net Interactive Frontend JS
   - Light / Dark theme toggle (persisted in localStorage)
   - Responsive mobile sidebar drawer
   - Animated SVG BP Gauge needle sweep
   - Animated number count-up (BP, BMI, risk %)
   - Animated Hypertension Risk Probability progress bar & pin
   - Interactive HTML5 Canvas Sparkline & History Chart with hover tooltips
   - Download PDF button loading feedback
   - Respects prefers-reduced-motion
   ========================================================================== */

(function () {
  // Apply saved theme immediately if script runs before paint
  const savedTheme = localStorage.getItem("bpnet-theme");
  if (savedTheme === "dark" || savedTheme === "light") {
    document.documentElement.setAttribute("data-theme", savedTheme);
  }
})();

document.addEventListener("DOMContentLoaded", () => {
  const prefersReduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // 1. Light / Dark Mode Toggle
  const themeBtn = document.getElementById("theme-toggle");
  if (themeBtn) {
    themeBtn.addEventListener("click", () => {
      const current = document.documentElement.getAttribute("data-theme") === "dark" ? "dark" : "light";
      const next = current === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", next);
      localStorage.setItem("bpnet-theme", next);
      // Redraw charts with updated theme colors
      window.dispatchEvent(new Event("bpnet-theme-change"));
    });
  }

  // 2. Mobile Sidebar Drawer
  const menuBtn = document.getElementById("menu-toggle");
  const sidebar = document.getElementById("sidebar");
  const backdrop = document.getElementById("sidebar-backdrop");

  function closeSidebar() {
    if (sidebar) sidebar.classList.remove("open");
    if (backdrop) backdrop.classList.remove("open");
  }

  if (menuBtn && sidebar) {
    menuBtn.addEventListener("click", () => {
      const isOpen = sidebar.classList.toggle("open");
      if (backdrop) backdrop.classList.toggle("open", isOpen);
    });
  }
  if (backdrop) {
    backdrop.addEventListener("click", closeSidebar);
  }

  // 3. Live BMI Preview in Input Form
  const heightInput = document.getElementById("height");
  const weightInput = document.getElementById("weight");
  const bmiBadge = document.getElementById("bmi-preview-value");

  function updateBmi() {
    if (!heightInput || !weightInput || !bmiBadge) return;
    const h = parseFloat(heightInput.value);
    const w = parseFloat(weightInput.value);
    if (h >= 120 && h <= 220 && w >= 30 && w <= 200) {
      bmiBadge.textContent = (w / Math.pow(h / 100, 2)).toFixed(1);
    } else {
      bmiBadge.textContent = "--";
    }
  }
  if (heightInput && weightInput) {
    heightInput.addEventListener("input", updateBmi);
    weightInput.addEventListener("input", updateBmi);
    updateBmi();
  }

  // 4. Animated BP Gauge Needle Sweep
  const needle = document.getElementById("bp-gauge-needle");
  if (needle) {
    const targetAngle = parseFloat(needle.getAttribute("data-angle") || "0");
    if (prefersReduced) {
      needle.style.transform = `rotate(${targetAngle}deg)`;
    } else {
      requestAnimationFrame(() => {
        setTimeout(() => {
          needle.style.transform = `rotate(${targetAngle}deg)`;
        }, 120);
      });
    }
  }

  // 5. Animated Risk Probability Bar & Pin
  const riskFill = document.getElementById("risk-bar-fill");
  const riskPin = document.getElementById("risk-bar-pin");
  if (riskFill && riskPin) {
    const pct = Math.max(0, Math.min(100, parseFloat(riskFill.getAttribute("data-pct") || "0")));
    const pinPct = Math.max(2, Math.min(98, pct));
    if (prefersReduced) {
      riskFill.style.width = `${pct}%`;
      riskPin.style.left = `${pinPct}%`;
    } else {
      requestAnimationFrame(() => {
        setTimeout(() => {
          riskFill.style.width = `${pct}%`;
          riskPin.style.left = `${pinPct}%`;
        }, 150);
      });
    }
  }

  // 6. Animated Count-Up Numbers
  document.querySelectorAll("[data-count-to]").forEach((el) => {
    const target = parseFloat(el.getAttribute("data-count-to"));
    const decimals = parseInt(el.getAttribute("data-decimals") || "0", 10);
    const suffix = el.getAttribute("data-suffix") || "";
    if (Number.isNaN(target)) return;

    if (prefersReduced) {
      el.textContent = target.toFixed(decimals) + suffix;
      return;
    }

    const duration = 850;
    const start = performance.now();
    function tick(now) {
      const progress = Math.min(1, (now - start) / duration);
      const eased = 1 - Math.pow(1 - progress, 3);
      const val = target * eased;
      el.textContent = val.toFixed(decimals) + suffix;
      if (progress < 1) requestAnimationFrame(tick);
      else el.textContent = target.toFixed(decimals) + suffix;
    }
    requestAnimationFrame(tick);
  });

  // 7. Download PDF Button Loading Feedback
  document.querySelectorAll("[data-pdf-btn]").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (btn.classList.contains("is-loading")) return;
      const label = btn.querySelector(".btn-label");
      const origText = label ? label.textContent : "";
      const spinner = document.createElement("span");
      spinner.className = "btn-spinner";
      btn.classList.add("is-loading");
      btn.prepend(spinner);
      if (label) label.textContent = "Generating PDF...";

      setTimeout(() => {
        btn.classList.remove("is-loading");
        if (spinner.parentNode) spinner.remove();
        if (label) label.textContent = origText;
      }, 1800);
    });
  });

  // 8. Interactive Canvas Trend / Sparkline Charts with Hover Tooltips
  const chartDataEl = document.getElementById("bp-chart-data");
  if (chartDataEl) {
    let points = [];
    try {
      points = JSON.parse(chartDataEl.textContent || "[]");
    } catch (e) {
      points = [];
    }

    const sparkCanvas = document.getElementById("bpSparklineChart");
    const sparkTip = document.getElementById("sparkline-tooltip");
    if (sparkCanvas && points.length > 0) {
      initInteractiveChart(sparkCanvas, sparkTip, points, true);
    }

    const fullCanvas = document.getElementById("bpHistoryChart");
    const fullTip = document.getElementById("history-tooltip");
    if (fullCanvas && points.length > 0) {
      initInteractiveChart(fullCanvas, fullTip, points, false);
    }
  }
});

function initInteractiveChart(canvas, tooltip, points, compact) {
  let coords = [];

  function isDark() {
    return document.documentElement.getAttribute("data-theme") === "dark";
  }

  function render(hoverIndex) {
    const ctx = canvas.getContext("2d");
    const dpr = window.devicePixelRatio || 1;
    const cssW = canvas.parentElement.clientWidth || 320;
    const cssH = canvas.parentElement.clientHeight || (compact ? 165 : 255);

    canvas.width = cssW * dpr;
    canvas.height = cssH * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    const padL = compact ? 34 : 44;
    const padR = 14;
    const padT = 16;
    const padB = compact ? 24 : 34;
    const plotW = Math.max(40, cssW - padL - padR);
    const plotH = Math.max(40, cssH - padT - padB);

    const gridColor = isDark() ? "#1e293b" : "#e2e8f0";
    const textColor = isDark() ? "#94a3b8" : "#64748b";
    const sysColor = isDark() ? "#2dd4bf" : "#0f766e";
    const diaColor = isDark() ? "#38bdf8" : "#0284c7";
    const measColor = "#ef4444";

    ctx.clearRect(0, 0, cssW, cssH);

    // Y range
    let minY = 55;
    let maxY = 175;
    points.forEach((p) => {
      [p.pred_sys, p.pred_dia, p.meas_sys, p.meas_dia].forEach((v) => {
        if (typeof v === "number") {
          if (v - 12 < minY) minY = Math.floor((v - 12) / 10) * 10;
          if (v + 12 > maxY) maxY = Math.ceil((v + 12) / 10) * 10;
        }
      });
    });

    const yPos = (val) => padT + ((maxY - val) / (maxY - minY)) * plotH;
    const xPos = (i) =>
      points.length === 1
        ? padL + plotW / 2
        : padL + (i / (points.length - 1)) * plotW;

    // Horizontal grid lines
    ctx.font = "11px Inter, system-ui, sans-serif";
    ctx.strokeStyle = gridColor;
    ctx.fillStyle = textColor;
    ctx.lineWidth = 1;
    const stepY = compact ? 40 : 20;
    for (let v = minY; v <= maxY; v += stepY) {
      const y = yPos(v);
      ctx.beginPath();
      ctx.moveTo(padL, y);
      ctx.lineTo(cssW - padR, y);
      ctx.stroke();
      ctx.textAlign = "right";
      ctx.fillText(String(v), padL - 7, y + 4);
    }

    // Threshold 140 line
    if (140 >= minY && 140 <= maxY) {
      const y140 = yPos(140);
      ctx.save();
      ctx.setLineDash([4, 4]);
      ctx.strokeStyle = "rgba(239, 68, 68, 0.45)";
      ctx.beginPath();
      ctx.moveTo(padL, y140);
      ctx.lineTo(cssW - padR, y140);
      ctx.stroke();
      ctx.restore();
    }

    // Hover vertical guide
    if (typeof hoverIndex === "number" && hoverIndex >= 0 && hoverIndex < points.length) {
      const hx = xPos(hoverIndex);
      ctx.save();
      ctx.strokeStyle = isDark() ? "rgba(255,255,255,0.18)" : "rgba(15,23,42,0.15)";
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(hx, padT);
      ctx.lineTo(hx, padT + plotH);
      ctx.stroke();
      ctx.restore();
    }

    // Soft area fill under systolic
    ctx.save();
    const grad = ctx.createLinearGradient(0, padT, 0, padT + plotH);
    grad.addColorStop(0, isDark() ? "rgba(45, 212, 191, 0.22)" : "rgba(15, 118, 110, 0.16)");
    grad.addColorStop(1, "rgba(15, 118, 110, 0.0)");
    ctx.beginPath();
    points.forEach((p, i) => {
      const x = xPos(i);
      const y = yPos(p.pred_sys);
      if (i === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    });
    if (points.length > 1) {
      ctx.lineTo(xPos(points.length - 1), padT + plotH);
      ctx.lineTo(xPos(0), padT + plotH);
      ctx.closePath();
      ctx.fillStyle = grad;
      ctx.fill();
    }
    ctx.restore();

    function drawLine(key, color, dashed) {
      ctx.save();
      ctx.strokeStyle = color;
      ctx.fillStyle = color;
      ctx.lineWidth = compact ? 2.2 : 2.5;
      ctx.lineJoin = "round";
      ctx.lineCap = "round";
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
          const r = hoverIndex === i ? 5.5 : (compact ? 3 : 3.8);
          ctx.beginPath();
          ctx.arc(x, y, r, 0, Math.PI * 2);
          ctx.fill();
          if (hoverIndex === i) {
            ctx.strokeStyle = isDark() ? "#0b1120" : "#ffffff";
            ctx.lineWidth = 2;
            ctx.stroke();
          }
        }
      });
      ctx.restore();
    }

    drawLine("pred_sys", sysColor, false);
    drawLine("pred_dia", diaColor, false);
    drawLine("meas_sys", measColor, true);

    // X-axis labels
    ctx.fillStyle = textColor;
    ctx.textAlign = "center";
    const stepX = Math.max(1, Math.ceil(points.length / (compact ? 3 : 6)));
    points.forEach((p, i) => {
      if (i % stepX === 0 || i === points.length - 1) {
        const lbl = compact ? p.label.slice(0, 5) : p.label;
        ctx.fillText(lbl, xPos(i), cssH - 8);
      }
    });

    coords = points.map((p, i) => ({ x: xPos(i), y: yPos(p.pred_sys), point: p }));
  }

  render(null);

  canvas.addEventListener("mousemove", (e) => {
    if (!coords.length) return;
    const rect = canvas.getBoundingClientRect();
    const mx = e.clientX - rect.left;
    let nearest = 0;
    let bestDist = Infinity;
    coords.forEach((c, i) => {
      const d = Math.abs(c.x - mx);
      if (d < bestDist) {
        bestDist = d;
        nearest = i;
      }
    });
    render(nearest);

    if (tooltip) {
      const c = coords[nearest];
      const p = c.point;
      let html = `<div><strong>${p.label}</strong></div>`;
      html += `<div class="tooltip-val">Pred: ${p.pred_sys} / ${p.pred_dia} mmHg</div>`;
      if (typeof p.meas_sys === "number" && typeof p.meas_dia === "number") {
        html += `<div class="tooltip-val">Meas: ${p.meas_sys} / ${p.meas_dia} mmHg</div>`;
      }
      tooltip.innerHTML = html;
      tooltip.style.left = `${Math.max(55, Math.min(rect.width - 55, c.x))}px`;
      tooltip.style.top = `${Math.max(46, c.y)}px`;
      tooltip.classList.add("show");
    }
  });

  canvas.addEventListener("mouseleave", () => {
    render(null);
    if (tooltip) tooltip.classList.remove("show");
  });

  window.addEventListener("resize", () => render(null));
  window.addEventListener("bpnet-theme-change", () => render(null));
}
