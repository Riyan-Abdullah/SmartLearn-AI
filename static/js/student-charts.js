/**
 * SmartLearn AI — Student Dashboard Interactive Performance Graph (Chart.js)
 *
 * Plots genuine AcademicRecord grades (G1, G2), ML Estimated Final Grade (G3),
 * Attendance %, and Assignment Score % in Midnight Purple + Violet dark styling.
 */

document.addEventListener("DOMContentLoaded", () => {
  const dataEl = document.getElementById("student-progress-data");
  const canvas = document.getElementById("student-progress-canvas");
  if (!dataEl || !canvas || typeof window.Chart === "undefined") return;

  let payload;
  try {
    payload = JSON.parse(dataEl.textContent || "{}");
  } catch {
    return;
  }

  if (!payload.hasRecords) return;

  const ctx = canvas.getContext("2d");
  if (!ctx) return;

  const buildGradient = (topColor, bottomColor) => {
    const grad = ctx.createLinearGradient(0, 0, 0, 260);
    grad.addColorStop(0, topColor);
    grad.addColorStop(1, bottomColor);
    return grad;
  };

  const tooltipConfig = {
    backgroundColor: "#191329",
    titleColor: "#F8FAFC",
    bodyColor: "#E2E8F0",
    borderColor: "rgba(139, 92, 246, 0.55)",
    borderWidth: 1,
    padding: 12,
    cornerRadius: 12,
    displayColors: true,
    boxPadding: 5,
  };

  const commonScaleOptions = (maxVal, suffix) => ({
    x: {
      grid: { color: "rgba(48, 38, 65, 0.45)", drawBorder: false },
      ticks: {
        color: "#A1A1AA",
        font: { family: "Plus Jakarta Sans, sans-serif", size: 11, weight: "600" },
      },
    },
    y: {
      min: 0,
      max: maxVal,
      grid: { color: "rgba(48, 38, 65, 0.45)", drawBorder: false },
      ticks: {
        color: "#A1A1AA",
        font: { family: "Plus Jakarta Sans, sans-serif", size: 11 },
        callback: (val) => `${val}${suffix}`,
      },
    },
  });

  const buildGradesConfig = () => {
    // Single record with G1/G2/Est. G3 -> smooth trajectory curve across stages
    if (payload.recordCount === 1 && payload.latestGradePoints && payload.latestGradePoints.length) {
      return {
        type: "line",
        data: {
          labels: payload.latestGradePoints.map((p) => p.label),
          datasets: [
            {
              label: "Grade Trajectory (0–20)",
              data: payload.latestGradePoints.map((p) => p.value),
              borderColor: "#C084FC",
              backgroundColor: buildGradient("rgba(139, 92, 246, 0.38)", "rgba(139, 92, 246, 0.02)"),
              borderWidth: 3,
              fill: true,
              tension: 0.35,
              pointRadius: 6,
              pointHoverRadius: 8,
              pointBackgroundColor: ["#8B5CF6", "#C084FC", "#E879F9"],
              pointBorderColor: "#090711",
              pointBorderWidth: 2,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { labels: { color: "#E2E8F0", font: { family: "Plus Jakarta Sans, sans-serif", size: 12, weight: "600" } } },
            tooltip: {
              ...tooltipConfig,
              callbacks: {
                label: (ctxItem) => ` ${ctxItem.parsed.y} / 20`,
              },
            },
          },
          scales: commonScaleOptions(20, ""),
        },
      };
    }

    // Multiple historical records -> multi-series trend across dates
    return {
      type: "line",
      data: {
        labels: payload.timelineLabels,
        datasets: [
          {
            label: "Period 1 (G1)",
            data: payload.g1Series,
            borderColor: "#8B5CF6",
            backgroundColor: "rgba(139, 92, 246, 0.15)",
            borderWidth: 2.5,
            tension: 0.35,
            pointRadius: 4,
            spanGaps: true,
          },
          {
            label: "Period 2 (G2)",
            data: payload.g2Series,
            borderColor: "#C084FC",
            backgroundColor: buildGradient("rgba(192, 132, 252, 0.32)", "rgba(192, 132, 252, 0.02)"),
            borderWidth: 3,
            fill: true,
            tension: 0.35,
            pointRadius: 5,
            spanGaps: true,
          },
          {
            label: "Est. Final (G3 · ML)",
            data: payload.g3EstSeries,
            borderColor: "#E879F9",
            borderDash: [6, 4],
            backgroundColor: "rgba(232, 121, 249, 0.1)",
            borderWidth: 2.5,
            tension: 0.35,
            pointRadius: 5,
            spanGaps: true,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: "index", intersect: false },
        plugins: {
          legend: { labels: { color: "#E2E8F0", usePointStyle: true, font: { family: "Plus Jakarta Sans, sans-serif", size: 11, weight: "600" } } },
          tooltip: {
            ...tooltipConfig,
            callbacks: {
              label: (ctxItem) =>
                ctxItem.parsed.y !== null ? ` ${ctxItem.dataset.label}: ${ctxItem.parsed.y} / 20` : null,
            },
          },
        },
        scales: commonScaleOptions(20, ""),
      },
    };
  };

  const buildEngagementConfig = () => {
    const isSingle = payload.recordCount === 1;
    return {
      type: isSingle ? "bar" : "line",
      data: {
        labels: payload.timelineLabels,
        datasets: [
          {
            label: "Attendance (%)",
            data: payload.attendanceSeries,
            borderColor: "#34D399",
            backgroundColor: isSingle
              ? "rgba(52, 211, 153, 0.72)"
              : buildGradient("rgba(52, 211, 153, 0.28)", "rgba(52, 211, 153, 0.02)"),
            borderWidth: isSingle ? 0 : 2.8,
            borderRadius: isSingle ? 10 : 0,
            barPercentage: 0.45,
            fill: !isSingle,
            tension: 0.35,
            pointRadius: 5,
          },
          {
            label: "Assignment Score (%)",
            data: payload.assignmentSeries,
            borderColor: "#C084FC",
            backgroundColor: isSingle
              ? "rgba(139, 92, 246, 0.78)"
              : buildGradient("rgba(139, 92, 246, 0.28)", "rgba(139, 92, 246, 0.02)"),
            borderWidth: isSingle ? 0 : 2.8,
            borderRadius: isSingle ? 10 : 0,
            barPercentage: 0.45,
            fill: !isSingle,
            tension: 0.35,
            pointRadius: 5,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: "index", intersect: false },
        plugins: {
          legend: { labels: { color: "#E2E8F0", usePointStyle: true, font: { family: "Plus Jakarta Sans, sans-serif", size: 11, weight: "600" } } },
          tooltip: {
            ...tooltipConfig,
            callbacks: {
              label: (ctxItem) => ` ${ctxItem.dataset.label}: ${ctxItem.parsed.y}%`,
            },
          },
        },
        scales: commonScaleOptions(100, "%"),
      },
    };
  };

  const tabButtons = document.querySelectorAll("[data-progress-tab]");
  const initialTab =
    payload.latestGradePoints && payload.latestGradePoints.length ? "grades" : "engagement";

  let activeChart = new window.Chart(
    ctx,
    initialTab === "grades" ? buildGradesConfig() : buildEngagementConfig()
  );

  const syncButtons = (tab) => {
    tabButtons.forEach((btn) => {
      const isSelected = btn.getAttribute("data-progress-tab") === tab;
      btn.setAttribute("aria-pressed", String(isSelected));
      btn.classList.toggle("bg-gradient-to-r", isSelected);
      btn.classList.toggle("from-purple-deep", isSelected);
      btn.classList.toggle("to-violet-primary", isSelected);
      btn.classList.toggle("text-white", isSelected);
      btn.classList.toggle("shadow-xs", isSelected);
      btn.classList.toggle("text-ink-secondary", !isSelected);
      btn.classList.toggle("hover:text-ink-primary", !isSelected);
    });
  };

  syncButtons(initialTab);

  tabButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      const targetTab = btn.getAttribute("data-progress-tab");
      if (!targetTab) return;
      if (targetTab === "grades" && (!payload.latestGradePoints || !payload.latestGradePoints.length)) {
        return;
      }
      activeChart.destroy();
      activeChart = new window.Chart(
        ctx,
        targetTab === "grades" ? buildGradesConfig() : buildEngagementConfig()
      );
      syncButtons(targetTab);
    });
  });
});
