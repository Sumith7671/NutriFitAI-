/**
 * NutriFit AI - Admin Portal Controller
 * System Metrics, Real-time Food Price Editor, User Directory
 */

async function loadAdminPortal() {
  try {
    const stats = await apiRequest("/api/admin/stats");
    renderAdminStats(stats);

    const foods = await apiRequest("/api/food/search?limit=100");
    renderAdminFoodsTable(foods);
  } catch (err) {
    showToast(err.message, "error");
  }
}

function renderAdminStats(stats) {
  document.getElementById("admin-stat-users").textContent = stats.total_registered_users;
  document.getElementById("admin-stat-foods").textContent = stats.total_food_items;
  document.getElementById("admin-stat-recipes").textContent = stats.total_recipes;
  document.getElementById("admin-stat-exercises").textContent = stats.total_exercises;
}

function renderAdminFoodsTable(foods) {
  const tbody = document.getElementById("admin-foods-table-body");
  if (!tbody) return;

  tbody.innerHTML = foods.map(f => {
    return `
      <tr style="border-bottom: 1px solid rgba(255,255,255,0.04);">
        <td style="padding: 0.75rem;"><strong style="color: var(--text-main);">${f.name}</strong></td>
        <td style="padding: 0.75rem;"><span class="goal-tag" style="font-size: 0.7rem;">${f.category}</span></td>
        <td style="padding: 0.75rem; color: var(--text-muted);">${f.serving_size} ${f.serving_unit}</td>
        <td style="padding: 0.75rem; font-family: var(--font-mono);">${Math.round(f.calories)} kcal</td>
        <td style="padding: 0.75rem; font-family: var(--font-mono); color: var(--primary);">${Math.round(f.protein)}g</td>
        <td style="padding: 0.75rem;">
          <input type="number" id="admin-price-input-${f.id}" class="form-control" style="width: 80px; padding: 4px 6px; font-size: 0.85rem;" value="${f.typical_price_inr}" step="1">
        </td>
        <td style="padding: 0.75rem;">
          <button class="btn btn-primary btn-sm" onclick="saveFoodPrice(${f.id})" style="font-size: 0.75rem; padding: 4px 10px;">
            <i class="fa-solid fa-floppy-disk"></i> Update
          </button>
        </td>
      </tr>
    `;
  }).join("");
}

async function saveFoodPrice(foodId) {
  const inp = document.getElementById(`admin-price-input-${foodId}`);
  if (!inp) return;

  const newPrice = parseFloat(inp.value);
  try {
    const res = await apiRequest("/api/admin/food/price", "PUT", {
      food_id: foodId,
      new_price_inr: newPrice
    });
    showToast(res.message, "success");
  } catch (err) {
    showToast(err.message, "error");
  }
}

// Manual Food Search in Tracker View
let selectedFoodForLog = null;

async function initFoodSearch() {
  const searchInput = document.getElementById("food-search-input");
  const catFilter = document.getElementById("food-category-filter");

  async function performSearch() {
    const q = searchInput.value.trim();
    const cat = catFilter.value;
    try {
      const items = await apiRequest(`/api/food/search?q=${encodeURIComponent(q)}&category=${encodeURIComponent(cat)}`);
      renderFoodSearchResults(items);
    } catch (e) {
      console.error("Food search error:", e);
    }
  }

  if (searchInput) searchInput.addEventListener("input", performSearch);
  if (catFilter) catFilter.addEventListener("change", performSearch);

  // Initial load
  performSearch();
}

function renderFoodSearchResults(items) {
  const container = document.getElementById("food-search-results");
  if (!container) return;

  if (items.length === 0) {
    container.innerHTML = `<p style="color: var(--text-dim); text-align: center; padding: 1.5rem;">No foods found.</p>`;
    return;
  }

  container.innerHTML = items.map(f => {
    return `
      <div class="glass-panel" style="padding: 0.85rem 1rem; display: flex; justify-content: space-between; align-items: center; cursor: pointer; transition: all var(--transition-fast);" onclick="selectFoodForLogging(${JSON.stringify(f).replace(/"/g, '&quot;')})">
        <div>
          <strong style="font-size: 0.95rem; color: var(--text-main);">${f.name}</strong>
          <div style="font-size: 0.75rem; color: var(--text-dim);">${f.category} • ${f.serving_size} ${f.serving_unit}</div>
        </div>
        <div style="text-align: right; font-family: var(--font-mono); font-size: 0.8rem;">
          <div style="font-weight: 700; color: var(--primary);">${Math.round(f.calories)} kcal</div>
          <div style="color: var(--text-muted); font-size: 0.75rem;">${Math.round(f.protein)}g P • ₹${f.typical_price_inr}</div>
        </div>
      </div>
    `;
  }).join("");
}

function selectFoodForLogging(food) {
  selectedFoodForLog = food;
  document.getElementById("sel-food-name").textContent = food.name;
  document.getElementById("sel-food-cals").textContent = `Base: ${Math.round(food.calories)} kcal • ${Math.round(food.protein)}g Protein (per ${food.serving_size} ${food.serving_unit})`;
  document.getElementById("log-qty").value = food.serving_size;
  document.getElementById("log-unit").value = food.serving_unit === "piece" ? "piece" : (food.serving_unit === "ml" ? "ml" : "g");
  document.getElementById("btn-submit-food-log").disabled = false;
}

document.addEventListener("DOMContentLoaded", () => {
  const btnSubmitLog = document.getElementById("btn-submit-food-log");
  if (btnSubmitLog) {
    btnSubmitLog.addEventListener("click", async () => {
      if (!selectedFoodForLog) return;
      const mealType = document.getElementById("log-meal-type").value;
      const qty = parseFloat(document.getElementById("log-qty").value);
      const unit = document.getElementById("log-unit").value;

      try {
        const res = await apiRequest("/api/food/log", "POST", {
          food_item_id: selectedFoodForLog.id,
          food_name: selectedFoodForLog.name,
          meal_type: mealType,
          serving_quantity: qty,
          serving_unit: unit
        });
        showToast(res.message, "success");
        loadDashboard();
        switchView("dashboard");
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  }
});

// Global exports
window.loadAdminPortal = loadAdminPortal;
window.saveFoodPrice = saveFoodPrice;
window.initFoodSearch = initFoodSearch;
window.selectFoodForLogging = selectFoodForLogging;
