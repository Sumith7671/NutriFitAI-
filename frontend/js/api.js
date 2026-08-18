/**
 * NutriFit AI - Core API Client & State Management
 */

const API_BASE = "";

const state = {
  token: localStorage.getItem("nutrifit_token") || null,
  user: JSON.parse(localStorage.getItem("nutrifit_user") || "null"),
  profile: null,
  activeView: "dashboard",
  currentWeeklyPlan: null,
  currentWorkoutPlan: null,
  todayNutrition: null
};

// Toast notification helper
function showToast(message, type = "info") {
  const existing = document.querySelector(".toast-notification");
  if (existing) existing.remove();

  const toast = document.createElement("div");
  toast.className = `toast-notification toast-${type}`;
  toast.style.cssText = `
    position: fixed;
    top: 20px;
    right: 20px;
    background: ${type === 'error' ? '#ef4444' : type === 'success' ? '#10b981' : '#1e293b'};
    color: white;
    padding: 12px 20px;
    border-radius: 8px;
    box-shadow: 0 8px 24px rgba(0,0,0,0.4);
    z-index: 9999;
    font-weight: 600;
    font-size: 0.9rem;
    display: flex;
    align-items: center;
    gap: 8px;
    animation: slideIn 0.3s ease-out;
  `;
  const icon = type === 'error' ? 'circle-exclamation' : type === 'success' ? 'circle-check' : 'circle-info';
  toast.innerHTML = `<i class="fa-solid fa-${icon}"></i> <span>${message}</span>`;
  document.body.appendChild(toast);

  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transition = 'opacity 0.4s ease';
    setTimeout(() => toast.remove(), 400);
  }, 3500);
}

// Modal Helpers
function openModal(modalId) {
  const modal = document.getElementById(modalId);
  if (modal) modal.classList.add("active");
}

function closeModal(modalId) {
  const modal = document.getElementById(modalId);
  if (modal) modal.classList.remove("active");
}

// Universal API Fetcher
async function apiRequest(endpoint, method = "GET", data = null, isFormData = false) {
  const headers = {};
  if (state.token) {
    headers["Authorization"] = `Bearer ${state.token}`;
  }
  if (!isFormData) {
    headers["Content-Type"] = "application/json";
  }

  const options = { method, headers };
  if (data) {
    options.body = isFormData ? data : JSON.stringify(data);
  }

  try {
    const response = await fetch(`${API_BASE}${endpoint}`, options);
    const result = await response.json().catch(() => ({}));
    if (!response.ok) {
      const errMsg = result.detail || result.message || "An unexpected error occurred.";
      throw new Error(errMsg);
    }
    return result;
  } catch (err) {
    console.error(`API Error [${endpoint}]:`, err);
    throw err;
  }
}

// View Routing & Navigation
function switchView(viewName) {
  state.activeView = viewName;
  
  // Hide all views
  document.querySelectorAll(".view-panel").forEach(panel => {
    panel.style.display = "none";
  });

  // Deactivate all nav items
  document.querySelectorAll(".nav-item, .bottom-nav-item").forEach(item => {
    item.classList.remove("active");
  });

  // Activate targeted view
  const targetView = document.getElementById(`view-${viewName}`);
  if (targetView) {
    targetView.style.display = "block";
  }

  // Activate nav links
  document.querySelectorAll(`[data-view="${viewName}"]`).forEach(item => {
    item.classList.add("active");
  });

  // View specific loaders
  if (viewName === "dashboard") {
    if (window.loadDashboard) window.loadDashboard();
  } else if (viewName === "nutrition") {
    if (window.loadNutritionPlan) window.loadNutritionPlan();
  } else if (viewName === "tracker") {
    if (window.initFoodSearch) window.initFoodSearch();
  } else if (viewName === "workout") {
    if (window.loadWorkoutPlan) window.loadWorkoutPlan();
  } else if (viewName === "progress") {
    if (window.loadProgressAnalytics) window.loadProgressAnalytics();
  } else if (viewName === "recipes") {
    if (window.loadRecipes) window.loadRecipes();
  } else if (viewName === "admin") {
    if (window.loadAdminPortal) window.loadAdminPortal();
  }

  window.scrollTo({ top: 0, behavior: 'smooth' });
}

// Global Nav Listeners
document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("[data-view]").forEach(elem => {
    elem.addEventListener("click", (e) => {
      e.preventDefault();
      const view = elem.getAttribute("data-view");
      if (view) switchView(view);
    });
  });

  // Theme Toggle
  const themeBtn = document.getElementById("theme-toggle-btn");
  if (themeBtn) {
    themeBtn.addEventListener("click", () => {
      const html = document.documentElement;
      const current = html.getAttribute("data-theme");
      const next = current === "dark" ? "light" : "dark";
      html.setAttribute("data-theme", next);
      themeBtn.innerHTML = next === "dark" ? '<i class="fa-solid fa-moon"></i>' : '<i class="fa-solid fa-sun"></i>';
    });
  }
});
