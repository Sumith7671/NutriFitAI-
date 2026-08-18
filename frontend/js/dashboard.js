/**
 * NutriFit AI - Dashboard Controller
 * Handles Calorie Meter, Macro Bars, Water Quick Log, Budget Monitor & Meals Timeline
 */

async function loadDashboard() {
  try {
    const data = await apiRequest("/api/food/today");
    state.todayNutrition = data;
    renderDashboard(data);
  } catch (err) {
    console.error("Dashboard load error:", err);
  }
}

function renderDashboard(data) {
  // 1. Calories Ring
  const calsConsumed = Math.round(data.calories.consumed);
  const calsTarget = Math.round(data.calories.target);
  const calsRemaining = Math.round(data.calories.remaining);
  const calsPct = Math.min(100, Math.max(0, data.calories.percentage));

  document.getElementById("dash-cals-consumed").textContent = calsConsumed.toLocaleString();
  document.getElementById("dash-cals-target").textContent = calsTarget.toLocaleString();
  document.getElementById("dash-cals-remaining").textContent = `${calsRemaining.toLocaleString()} kcal remaining`;

  // SVG circle circumference for r=90 is 2 * PI * 90 = 565.48
  const circleCircumference = 565.48;
  const offset = circleCircumference - (circleCircumference * (calsPct / 100));
  const svgMeter = document.getElementById("calorie-svg-meter");
  if (svgMeter) {
    svgMeter.style.strokeDashoffset = offset;
  }

  // 2. Macro Progress Bars
  const m = data.macros;
  // Protein
  document.getElementById("dash-prot-val").textContent = Math.round(m.protein.consumed);
  document.getElementById("dash-prot-target").textContent = Math.round(m.protein.target);
  document.getElementById("dash-prot-bar").style.width = `${Math.min(100, m.protein.percentage)}%`;

  // Carbs
  document.getElementById("dash-carbs-val").textContent = Math.round(m.carbs.consumed);
  document.getElementById("dash-carbs-target").textContent = Math.round(m.carbs.target);
  document.getElementById("dash-carbs-bar").style.width = `${Math.min(100, m.carbs.percentage)}%`;

  // Fat
  document.getElementById("dash-fat-val").textContent = Math.round(m.fat.consumed);
  document.getElementById("dash-fat-target").textContent = Math.round(m.fat.target);
  document.getElementById("dash-fat-bar").style.width = `${Math.min(100, m.fat.percentage)}%`;

  // Fiber
  document.getElementById("dash-fiber-val").textContent = Math.round(m.fiber.consumed);
  document.getElementById("dash-fiber-target").textContent = Math.round(m.fiber.target);
  document.getElementById("dash-fiber-bar").style.width = `${Math.min(100, m.fiber.percentage)}%`;

  // 3. Water Intake
  const waterLiters = (data.water.logged_ml / 1000).toFixed(1);
  const targetLiters = (data.water.target_ml / 1000).toFixed(1);
  document.getElementById("dash-water-val").textContent = waterLiters;
  document.getElementById("dash-water-target").textContent = targetLiters;
  document.getElementById("dash-water-pct").textContent = `${Math.round(data.water.percentage)}%`;

  // 4. Budget Tracker
  const b = data.budget;
  const sym = b.currency_symbol || "₹";
  document.getElementById("dash-budget-currency").textContent = sym;
  document.getElementById("dash-budget-currency2").textContent = sym;
  document.getElementById("dash-budget-spent").textContent = Math.round(b.spent);
  document.getElementById("dash-budget-target").textContent = Math.round(b.target);
  document.getElementById("dash-budget-remaining").textContent = `${sym}${Math.round(b.remaining)}`;

  const budgetStatusPill = document.getElementById("dash-budget-status");
  if (b.spent <= b.target) {
    budgetStatusPill.textContent = "On Budget";
    budgetStatusPill.style.color = "var(--primary)";
    budgetStatusPill.style.background = "rgba(16,185,129,0.15)";
  } else {
    budgetStatusPill.textContent = "Over Budget";
    budgetStatusPill.style.color = "var(--accent-rose)";
    budgetStatusPill.style.background = "rgba(244,63,94,0.15)";
  }

  // 5. Steps Tracker
  document.getElementById("dash-steps-val").textContent = data.steps.logged.toLocaleString();
  document.getElementById("dash-steps-target").textContent = data.steps.target.toLocaleString();
  const stepsPct = Math.round(Math.min(100, (data.steps.logged / Math.max(1, data.steps.target)) * 100));
  document.getElementById("dash-steps-pct").textContent = `${stepsPct}%`;

  // 6. Workout Status
  const workoutStatusPill = document.getElementById("dash-workout-status");
  if (data.workout_completed) {
    workoutStatusPill.textContent = "Completed ✓";
    workoutStatusPill.style.background = "rgba(16,185,129,0.15)";
    workoutStatusPill.style.color = "var(--primary)";
  } else {
    workoutStatusPill.textContent = "Scheduled Today";
    workoutStatusPill.style.background = "rgba(139,92,246,0.15)";
    workoutStatusPill.style.color = "var(--accent-purple)";
  }

  // 7. Render Meals Timeline List
  renderTodayMealsList(data.logged_items);
}

function renderTodayMealsList(items) {
  const container = document.getElementById("dash-meals-timeline-list");
  if (!container) return;

  if (!items || items.length === 0) {
    container.innerHTML = `
      <div style="text-align: center; padding: 2.5rem 1rem; color: var(--text-dim);">
        <i class="fa-solid fa-utensils" style="font-size: 2.5rem; margin-bottom: 0.75rem; opacity: 0.4;"></i>
        <p style="font-weight: 600; color: var(--text-muted);">No meals logged yet today</p>
        <p style="font-size: 0.8rem; margin-top: 4px;">Click the AI Camera Scanner or 'Add Item' button above to track your food.</p>
      </div>
    `;
    return;
  }

  container.innerHTML = items.map(item => {
    const badgeClass = `badge-${item.meal_type.toLowerCase()}`;
    return `
      <div class="meal-item-row">
        <div class="meal-left">
          <span class="meal-badge ${badgeClass}">${item.meal_type}</span>
          <div class="meal-details">
            <h5>${item.food_name} ${item.is_scanned ? '<span style="font-size: 0.7rem; color: var(--secondary); margin-left: 4px;"><i class="fa-solid fa-camera"></i> Scanned</span>' : ''}</h5>
            <p>${item.quantity} ${item.unit} • Logged at ${item.logged_at}</p>
          </div>
        </div>
        <div class="meal-right" style="display: flex; align-items: center; gap: 1rem;">
          <div>
            <div class="meal-cals">${Math.round(item.calories)} kcal</div>
            <div class="meal-macros">${Math.round(item.protein)}g P • ${Math.round(item.carbs)}g C • ${Math.round(item.fat)}g F</div>
          </div>
          <button class="btn-icon btn-sm" onclick="deleteFoodLogItem(${item.id})" title="Delete entry" style="color: var(--accent-rose);">
            <i class="fa-solid fa-trash-can"></i>
          </button>
        </div>
      </div>
    `;
  }).join("");
}

async function deleteFoodLogItem(logId) {
  try {
    await apiRequest(`/api/food/log/${logId}`, "DELETE");
    showToast("Logged food removed.", "info");
    loadDashboard();
  } catch (err) {
    showToast(err.message, "error");
  }
}

// Event Listeners
document.addEventListener("DOMContentLoaded", () => {
  // Quick Action Buttons
  const cardScan = document.getElementById("card-action-scan");
  const cardLog = document.getElementById("card-action-log");
  const cardCoach = document.getElementById("card-action-coach");
  const cardRecipes = document.getElementById("card-action-recipes");
  const btnHeaderScan = document.getElementById("btn-header-scan");
  const btnQuickLog = document.getElementById("btn-quick-log");
  const btnAddFoodLog = document.getElementById("btn-add-food-log");
  const btnAddWater = document.getElementById("btn-add-water");
  const btnNavNutrition = document.getElementById("btn-nav-nutrition");
  const btnDashStartWorkout = document.getElementById("btn-dash-start-workout");

  if (cardScan) cardScan.addEventListener("click", () => switchView("scanner"));
  if (btnHeaderScan) btnHeaderScan.addEventListener("click", () => switchView("scanner"));
  if (cardLog) cardLog.addEventListener("click", () => switchView("tracker"));
  if (btnQuickLog) btnQuickLog.addEventListener("click", () => switchView("tracker"));
  if (btnAddFoodLog) btnAddFoodLog.addEventListener("click", () => switchView("tracker"));
  if (cardCoach) cardCoach.addEventListener("click", () => switchView("coach"));
  if (cardRecipes) cardRecipes.addEventListener("click", () => switchView("recipes"));
  if (btnNavNutrition) btnNavNutrition.addEventListener("click", () => switchView("nutrition"));
  if (btnDashStartWorkout) btnDashStartWorkout.addEventListener("click", () => switchView("workout"));

  // Quick Add Water (+250ml)
  if (btnAddWater) {
    btnAddWater.addEventListener("click", async () => {
      try {
        const res = await apiRequest("/api/food/water", "POST", { amount_ml: 250 });
        showToast("Added 250ml water glass! 💧", "success");
        loadDashboard();
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  }

  // Update Steps Prompt
  const btnSteps = document.getElementById("btn-quick-log-steps");
  if (btnSteps) {
    btnSteps.addEventListener("click", async () => {
      const current = state.todayNutrition ? state.todayNutrition.steps.logged : 8000;
      const val = prompt("Enter today's total steps count:", current);
      if (val !== null && !isNaN(val)) {
        try {
          await apiRequest("/api/progress/log", "POST", { steps_count: parseInt(val) });
          showToast("Steps logged!", "success");
          loadDashboard();
        } catch (err) {
          showToast(err.message, "error");
        }
      }
    });
  }
});

// Export globally
window.loadDashboard = loadDashboard;
window.deleteFoodLogItem = deleteFoodLogItem;
