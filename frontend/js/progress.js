/**
 * NutriFit AI - Progress Analytics & Gamification Badges
 */

let weightChartInstance = null;
let calorieChartInstance = null;
let currentProgressTimeframe = "weekly";

async function loadProgressAnalytics() {
  try {
    const summary = await apiRequest("/api/progress/summary");
    renderProgressSummary(summary);

    const chartData = await apiRequest(`/api/progress/charts?timeframe=${currentProgressTimeframe}`);
    renderProgressCharts(chartData);
  } catch (err) {
    showToast(err.message, "error");
  }
}

function renderProgressSummary(s) {
  document.getElementById("prog-current-weight").textContent = `${s.current_weight_kg} kg`;
  document.getElementById("prog-weight-diff").textContent = `Started at ${s.start_weight_kg} kg (${s.weight_change_kg > 0 ? '+' : ''}${s.weight_change_kg} kg)`;
  document.getElementById("prog-streak-val").textContent = `🔥 ${s.current_streak_days} Days`;
  document.getElementById("prog-workouts-count").textContent = `${s.total_workouts}`;
  document.getElementById("prog-target-weight").textContent = `${s.target_weight_kg} kg`;

  // Render Achievements Grid
  const badgesContainer = document.getElementById("achievements-badges-grid");
  if (!badgesContainer || !s.badges) return;

  badgesContainer.innerHTML = s.badges.map(b => {
    return `
      <div class="glass-panel" style="padding: 1.25rem; display: flex; align-items: center; gap: 1rem; border-color: ${b.is_unlocked ? 'rgba(16,185,129,0.3)' : 'rgba(255,255,255,0.05)'}; background: ${b.is_unlocked ? 'rgba(16,185,129,0.06)' : 'rgba(255,255,255,0.02)'}; opacity: ${b.is_unlocked ? '1' : '0.55'};">
        <div style="font-size: 2.2rem; filter: ${b.is_unlocked ? 'none' : 'grayscale(1)'};">${b.icon}</div>
        <div>
          <h4 style="font-size: 0.95rem; font-weight: 700; color: ${b.is_unlocked ? 'var(--text-main)' : 'var(--text-muted)'};">${b.title}</h4>
          <p style="font-size: 0.75rem; color: var(--text-dim); margin-top: 2px;">${b.description}</p>
          <span style="font-size: 0.7rem; font-weight: 700; color: ${b.is_unlocked ? 'var(--primary)' : 'var(--text-dim)'}; margin-top: 4px; display: inline-block;">
            ${b.is_unlocked ? '✓ Unlocked' : '🔒 In Progress'}
          </span>
        </div>
      </div>
    `;
  }).join("");
}

function renderProgressCharts(data) {
  // 1. Weight Trend Line Chart
  const weightCtx = document.getElementById("chart-weight-canvas");
  if (weightCtx) {
    if (weightChartInstance) weightChartInstance.destroy();

    weightChartInstance = new Chart(weightCtx, {
      type: "line",
      data: {
        labels: data.labels,
        datasets: [{
          label: "Body Weight (kg)",
          data: data.weight.values,
          borderColor: "#06b6d4",
          backgroundColor: "rgba(6, 182, 212, 0.1)",
          borderWidth: 3,
          fill: true,
          tension: 0.4,
          pointRadius: 4,
          pointBackgroundColor: "#06b6d4"
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false }
        },
        scales: {
          x: { grid: { color: "rgba(255,255,255,0.05)" } },
          y: { grid: { color: "rgba(255,255,255,0.05)" } }
        }
      }
    });
  }

  // 2. Calorie Adherence Bar Chart
  const calCtx = document.getElementById("chart-calories-canvas");
  if (calCtx) {
    if (calorieChartInstance) calorieChartInstance.destroy();

    calorieChartInstance = new Chart(calCtx, {
      type: "bar",
      data: {
        labels: data.labels,
        datasets: [
          {
            label: "Consumed",
            data: data.calories.consumed,
            backgroundColor: "#10b981",
            borderRadius: 6
          },
          {
            label: "Target",
            data: data.calories.target,
            backgroundColor: "rgba(255,255,255,0.1)",
            borderRadius: 6
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { labels: { color: "#94a3b8" } }
        },
        scales: {
          x: { grid: { display: false } },
          y: { grid: { color: "rgba(255,255,255,0.05)" } }
        }
      }
    });
  }
}

document.addEventListener("DOMContentLoaded", () => {
  // Timeframe buttons
  document.querySelectorAll(".chart-tf-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".chart-tf-btn").forEach(b => {
        b.classList.remove("btn-primary");
        b.classList.add("btn-secondary");
      });
      btn.classList.remove("btn-secondary");
      btn.classList.add("btn-primary");
      currentProgressTimeframe = btn.getAttribute("data-tf");
      loadProgressAnalytics();
    });
  });

  // Log Progress Modal
  const btnOpenLogProgress = document.getElementById("btn-open-log-progress");
  const formLogProgress = document.getElementById("form-log-progress-metrics");

  if (btnOpenLogProgress) {
    btnOpenLogProgress.addEventListener("click", () => {
      const currentW = state.profile ? state.profile.weight_kg : 70;
      document.getElementById("inp-log-weight").value = currentW;
      openModal("modal-log-progress");
    });
  }

  if (formLogProgress) {
    formLogProgress.addEventListener("submit", async (e) => {
      e.preventDefault();
      const weight = parseFloat(document.getElementById("inp-log-weight").value);
      const waist = parseFloat(document.getElementById("inp-log-waist").value) || null;
      const steps = parseInt(document.getElementById("inp-log-steps-metric").value) || null;

      try {
        await apiRequest("/api/progress/log", "POST", {
          weight_kg: weight,
          waist_cm: waist,
          steps_count: steps
        });
        showToast("Body metrics logged successfully!", "success");
        closeModal("modal-log-progress");
        loadProgressAnalytics();
        loadDashboard();
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  }
});

// Global exports
window.loadProgressAnalytics = loadProgressAnalytics;
