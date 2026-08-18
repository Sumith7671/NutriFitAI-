/**
 * NutriFit AI - Recipe Library Controller
 */

let allRecipesCache = [];

async function loadRecipes() {
  try {
    const data = await apiRequest("/api/recipes");
    allRecipesCache = data;
    renderRecipes(data);
  } catch (err) {
    showToast(err.message, "error");
  }
}

function renderRecipes(recipes) {
  const container = document.getElementById("recipes-grid-container");
  if (!container) return;

  if (recipes.length === 0) {
    container.innerHTML = `<p style="color: var(--text-muted); text-align: center; padding: 2rem; grid-column: span 3;">No recipes matching your filters.</p>`;
    return;
  }

  container.innerHTML = recipes.map(r => {
    const tagsHtml = (r.tags || []).map(t => `<span class="goal-tag" style="font-size: 0.65rem; padding: 2px 6px;">${t}</span>`).join(" ");

    return `
      <div class="glass-panel" style="padding: 1.5rem; display: flex; flex-direction: column; justify-content: space-between;">
        <div>
          <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 0.5rem;">
            <span class="meal-badge badge-lunch">${r.meal_category}</span>
            <span style="font-family: var(--font-mono); font-weight: 700; color: var(--primary);">₹${r.estimated_cost_inr}</span>
          </div>
          <h3 style="font-size: 1.15rem; font-weight: 700; margin-bottom: 0.35rem;">${r.title}</h3>
          <p style="font-size: 0.8rem; color: var(--text-muted); margin-bottom: 1rem; line-height: 1.4;">${r.description || ''}</p>
          <div style="display: flex; gap: 4px; flex-wrap: wrap; margin-bottom: 1.25rem;">
            ${tagsHtml}
          </div>
        </div>

        <div>
          <div style="display: flex; justify-content: space-between; font-size: 0.8rem; color: var(--text-dim); padding: 8px 0; border-top: 1px solid var(--border-glass); margin-bottom: 1rem; font-family: var(--font-mono);">
            <span><strong>${Math.round(r.calories)} kcal</strong></span>
            <span>${Math.round(r.protein)}g Protein</span>
            <span>${r.total_time_mins || 20} mins</span>
          </div>
          <button class="btn btn-secondary btn-sm" style="width: 100%;" onclick="openRecipeDetailModal(${r.id})">
            <i class="fa-solid fa-utensils"></i> View Recipe & Cooking Steps
          </button>
        </div>
      </div>
    `;
  }).join("");
}

async function openRecipeDetailModal(recipeId) {
  const modalBody = document.getElementById("recipe-modal-body");
  modalBody.innerHTML = `<div style="text-align: center; padding: 2rem;"><i class="fa-solid fa-spinner fa-spin" style="font-size: 2rem; color: var(--primary);"></i></div>`;
  openModal("modal-recipe-detail");

  try {
    const r = await apiRequest(`/api/recipes/${recipeId}`);
    document.getElementById("modal-recipe-title").textContent = r.title;

    const ingredientsHtml = (r.ingredients || []).map(ing => `
      <li style="padding: 4px 0; border-bottom: 1px solid rgba(255,255,255,0.03); display: flex; justify-content: space-between;">
        <span>${ing.name}</span>
        <strong style="color: var(--text-main); font-family: var(--font-mono);">${ing.quantity} ${ing.unit}</strong>
      </li>
    `).join("");

    const stepsHtml = (r.instructions || []).map((step, idx) => `
      <div style="margin-bottom: 0.75rem; display: flex; gap: 0.75rem; font-size: 0.9rem;">
        <span style="font-weight: 700; color: var(--primary); font-family: var(--font-mono);">${idx + 1}.</span>
        <p style="color: var(--text-main); line-height: 1.4;">${step}</p>
      </div>
    `).join("");

    modalBody.innerHTML = `
      <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 1.5rem; margin-bottom: 1.5rem;">
        <div>
          <h4 style="font-size: 0.95rem; font-weight: 700; color: var(--secondary); margin-bottom: 0.75rem;"><i class="fa-solid fa-basket-shopping"></i> Ingredients</h4>
          <ul style="list-style: none; font-size: 0.85rem; color: var(--text-muted);">
            ${ingredientsHtml}
          </ul>
        </div>
        <div>
          <h4 style="font-size: 0.95rem; font-weight: 700; color: var(--primary); margin-bottom: 0.75rem;"><i class="fa-solid fa-chart-pie"></i> Nutritional Breakdown</h4>
          <div class="glass-panel" style="padding: 1rem; font-size: 0.85rem; font-family: var(--font-mono);">
            <div style="display: flex; justify-content: space-between; margin-bottom: 4px;"><span>Calories:</span> <strong>${r.calories} kcal</strong></div>
            <div style="display: flex; justify-content: space-between; margin-bottom: 4px;"><span>Protein:</span> <strong style="color: var(--primary);">${r.protein}g</strong></div>
            <div style="display: flex; justify-content: space-between; margin-bottom: 4px;"><span>Carbohydrates:</span> <strong>${r.carbs}g</strong></div>
            <div style="display: flex; justify-content: space-between; margin-bottom: 4px;"><span>Healthy Fats:</span> <strong>${r.fat}g</strong></div>
            <div style="display: flex; justify-content: space-between; margin-bottom: 4px;"><span>Dietary Fiber:</span> <strong>${r.fiber}g</strong></div>
            <div style="display: flex; justify-content: space-between;"><span>Estimated Cost:</span> <strong style="color: var(--primary);">₹${r.estimated_cost_inr}</strong></div>
          </div>
        </div>
      </div>

      <div>
        <h4 style="font-size: 0.95rem; font-weight: 700; color: var(--accent-orange); margin-bottom: 0.75rem;"><i class="fa-solid fa-fire-burner"></i> Step-by-Step Cooking Instructions</h4>
        <div style="background: rgba(255,255,255,0.02); padding: 1.25rem; border-radius: var(--radius-sm);">
          ${stepsHtml}
        </div>
      </div>
    `;
  } catch (err) {
    modalBody.innerHTML = `<p style="color: var(--accent-rose); text-align: center;">${err.message}</p>`;
  }
}

document.addEventListener("DOMContentLoaded", () => {
  // Search input
  const searchInput = document.getElementById("recipe-search-input");
  if (searchInput) {
    searchInput.addEventListener("input", (e) => {
      const q = e.target.value.toLowerCase();
      const filtered = allRecipesCache.filter(r => 
        r.title.toLowerCase().includes(q) || 
        (r.description && r.description.toLowerCase().includes(q))
      );
      renderRecipes(filtered);
    });
  }

  // Filter buttons
  document.querySelectorAll(".recipe-filter-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".recipe-filter-btn").forEach(b => {
        b.classList.remove("btn-primary");
        b.classList.add("btn-secondary");
      });
      btn.classList.remove("btn-secondary");
      btn.classList.add("btn-primary");

      const filterTag = btn.getAttribute("data-filter");
      if (filterTag === "all") {
        renderRecipes(allRecipesCache);
      } else if (filterTag === "Vegetarian") {
        renderRecipes(allRecipesCache.filter(r => r.is_vegetarian));
      } else {
        renderRecipes(allRecipesCache.filter(r => (r.tags || []).includes(filterTag)));
      }
    });
  });
});

// Global exports
window.loadRecipes = loadRecipes;
window.openRecipeDetailModal = openRecipeDetailModal;
