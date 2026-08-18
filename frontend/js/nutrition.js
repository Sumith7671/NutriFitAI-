/**
 * NutriFit AI - Nutrition Plan Controller
 * Handles 7-Day Plan Viewer, Single Meal Regenerator & Smart Substitutions
 */

let selectedDay = "Monday";

async function loadNutritionPlan() {
  try {
    const data = await apiRequest("/api/nutrition/plan/current");
    state.currentWeeklyPlan = data.weekly_plan;
    renderDailyMeals(selectedDay);
  } catch (err) {
    showToast(err.message, "error");
  }
}

function renderDailyMeals(day) {
  selectedDay = day;
  const container = document.getElementById("nutrition-meals-grid");
  if (!container || !state.currentWeeklyPlan) return;

  const dayData = state.currentWeeklyPlan[day];
  if (!dayData || !dayData.meals) {
    container.innerHTML = `<p style="color: var(--text-muted); text-align: center; padding: 2rem;">No plan generated for ${day}. Click 'Regenerate Full Plan'.</p>`;
    return;
  }

  const meals = dayData.meals;
  const mealOrder = ["Breakfast", "Lunch", "Snack", "Dinner"];

  container.innerHTML = mealOrder.map(mealType => {
    const meal = meals[mealType];
    if (!meal) return '';
    const badgeClass = `badge-${mealType.toLowerCase()}`;

    const itemsHtml = (meal.items || []).map(item => `
      <div style="display: flex; justify-content: space-between; align-items: center; padding: 6px 0; border-bottom: 1px solid rgba(255,255,255,0.04); font-size: 0.85rem;">
        <div>
          <strong style="color: var(--text-main);">${item.name}</strong>
          <span style="color: var(--text-dim); margin-left: 4px;">(${item.quantity} ${item.unit})</span>
        </div>
        <div style="font-family: var(--font-mono); color: var(--text-muted); display: flex; align-items: center; gap: 8px;">
          <span>${Math.round(item.calories)} kcal • ${Math.round(item.protein)}g P</span>
          <button class="btn-icon btn-sm" onclick="openSubstituteModal('${item.name.replace(/'/g, "\\'")}', ${item.quantity}, '${item.unit}')" title="Substitute food" style="width: 24px; height: 24px; font-size: 0.75rem;">
            <i class="fa-solid fa-shuffle"></i>
          </button>
        </div>
      </div>
    `).join("");

    return `
      <div class="glass-panel" style="padding: 1.5rem; display: flex; flex-direction: column; justify-content: space-between; border-color: rgba(255,255,255,0.07);">
        <div>
          <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem;">
            <span class="meal-badge ${badgeClass}">${mealType}</span>
            <span style="font-family: var(--font-mono); font-weight: 700; font-size: 0.85rem; color: var(--primary);">₹${Math.round(meal.cost)}</span>
          </div>
          <h4 style="font-size: 1.05rem; font-weight: 700; margin-bottom: 0.75rem;">${meal.name || mealType}</h4>
          <div style="margin-bottom: 1.25rem;">
            ${itemsHtml}
          </div>
        </div>

        <div>
          <div style="display: flex; justify-content: space-between; font-size: 0.8rem; color: var(--text-muted); padding: 8px 0; border-top: 1px solid var(--border-glass); margin-bottom: 1rem; font-family: var(--font-mono);">
            <span>Total: <strong>${Math.round(meal.calories)} kcal</strong></span>
            <span>P: <strong>${Math.round(meal.protein)}g</strong> • C: <strong>${Math.round(meal.carbs)}g</strong> • F: <strong>${Math.round(meal.fat)}g</strong></span>
          </div>
          <button class="btn btn-secondary btn-sm" style="width: 100%; font-size: 0.8rem;" onclick="regenerateMealItem('${mealType}', ${meal.calories}, ${meal.protein})">
            <i class="fa-solid fa-arrows-rotate"></i> Regenerate Meal
          </button>
        </div>
      </div>
    `;
  }).join("");
}

async function regenerateMealItem(mealType, targetCals, targetProt) {
  try {
    showToast(`Regenerating fresh ${mealType}...`, "info");
    const res = await apiRequest("/api/nutrition/plan/meal/regenerate", "POST", {
      meal_type: mealType,
      target_calories: targetCals,
      target_protein: targetProt
    });

    if (state.currentWeeklyPlan && state.currentWeeklyPlan[selectedDay]) {
      state.currentWeeklyPlan[selectedDay].meals[mealType] = res.meal;
      renderDailyMeals(selectedDay);
      showToast(`Fresh ${mealType} generated!`, "success");
    }
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function openSubstituteModal(foodName, qty, unit) {
  const content = document.getElementById("substitute-modal-content");
  content.innerHTML = `<div style="text-align: center; padding: 2rem;"><i class="fa-solid fa-spinner fa-spin" style="font-size: 2rem; color: var(--primary);"></i><p style="margin-top: 1rem;">Calculating optimal nutrient match...</p></div>`;
  openModal("modal-substitute");

  try {
    const res = await apiRequest("/api/nutrition/substitute", "POST", {
      food_name: foodName,
      quantity: qty,
      unit: unit
    });

    const orig = res.original_food;
    const sub = res.suggested_substitute;
    const diff = res.differences;

    content.innerHTML = `
      <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; margin-bottom: 1.5rem;">
        <div class="glass-panel" style="padding: 1.25rem; background: rgba(255,255,255,0.03);">
          <div style="font-size: 0.75rem; color: var(--text-dim); text-transform: uppercase;">Current Food</div>
          <h4 style="font-size: 1.1rem; font-weight: 700; margin: 4px 0;">${orig.name}</h4>
          <p style="font-size: 0.85rem; color: var(--text-muted);">${orig.quantity} ${orig.unit} • ₹${orig.cost}</p>
          <div style="margin-top: 8px; font-family: var(--font-mono); font-size: 0.85rem;">
            <strong>${orig.calories} kcal</strong> | ${orig.protein}g Protein
          </div>
        </div>

        <div class="glass-panel" style="padding: 1.25rem; background: rgba(16,185,129,0.08); border-color: rgba(16,185,129,0.3);">
          <div style="font-size: 0.75rem; color: var(--primary); text-transform: uppercase;">Smart AI Substitute</div>
          <h4 style="font-size: 1.1rem; font-weight: 700; margin: 4px 0; color: var(--primary);">${sub.name}</h4>
          <p style="font-size: 0.85rem; color: var(--text-muted);">${sub.quantity} ${sub.unit} • ₹${sub.cost}</p>
          <div style="margin-top: 8px; font-family: var(--font-mono); font-size: 0.85rem;">
            <strong>${sub.calories} kcal</strong> | ${sub.protein}g Protein
          </div>
        </div>
      </div>

      <div class="glass-panel" style="padding: 1rem; margin-bottom: 1.5rem; background: rgba(6,182,212,0.05); border-color: rgba(6,182,212,0.2);">
        <p style="font-size: 0.85rem; line-height: 1.5; color: var(--text-main);"><i class="fa-solid fa-calculator" style="color: var(--secondary)"></i> ${res.explanation}</p>
      </div>

      <button class="btn btn-primary" style="width: 100%;" onclick="closeModal('modal-substitute')"><i class="fa-solid fa-check"></i> Got it, thanks!</button>
    `;
  } catch (err) {
    content.innerHTML = `<p style="color: var(--accent-rose); text-align: center;">${err.message}</p>`;
  }
}

// Day Tab Switcher Listeners
document.addEventListener("DOMContentLoaded", () => {
  const dayTabs = document.querySelectorAll(".day-tab");
  dayTabs.forEach(tab => {
    tab.addEventListener("click", () => {
      dayTabs.forEach(t => {
        t.classList.remove("btn-primary", "active");
        t.classList.add("btn-secondary");
      });
      tab.classList.remove("btn-secondary");
      tab.classList.add("btn-primary", "active");
      renderDailyMeals(tab.getAttribute("data-day"));
    });
  });

  const btnRegenAll = document.getElementById("btn-regenerate-entire-plan");
  if (btnRegenAll) {
    btnRegenAll.addEventListener("click", async () => {
      btnRegenAll.disabled = true;
      btnRegenAll.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Regenerating 7 Days...';
      try {
        const res = await apiRequest("/api/nutrition/plan/generate", "POST");
        state.currentWeeklyPlan = res.weekly_plan;
        renderDailyMeals(selectedDay);
        showToast("Full 7-Day nutrition plan synthesized!", "success");
      } catch (err) {
        showToast(err.message, "error");
      } finally {
        btnRegenAll.disabled = false;
        btnRegenAll.innerHTML = '<i class="fa-solid fa-arrows-rotate"></i> Regenerate Full 7-Day Plan';
      }
    });
  }
});

// Export globally
window.loadNutritionPlan = loadNutritionPlan;
window.regenerateMealItem = regenerateMealItem;
window.openSubstituteModal = openSubstituteModal;
