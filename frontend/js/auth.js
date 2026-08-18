/**
 * NutriFit AI - Authentication & Session Handling
 */

document.addEventListener("DOMContentLoaded", () => {
  const formLogin = document.getElementById("form-login");
  const formRegister = document.getElementById("form-register");
  const tabLogin = document.getElementById("tab-login");
  const tabRegister = document.getElementById("tab-register");
  const btnLogout = document.getElementById("btn-logout");
  const btnDemoUser = document.getElementById("btn-quick-demo-user");
  const btnDemoAdmin = document.getElementById("btn-quick-demo-admin");

  // Auth Tabs Toggle
  if (tabLogin && tabRegister) {
    tabLogin.addEventListener("click", () => {
      tabLogin.style.background = "var(--bg-surface-elevated)";
      tabLogin.style.color = "white";
      tabRegister.style.background = "transparent";
      tabRegister.style.color = "var(--text-muted)";
      formLogin.style.display = "block";
      formRegister.style.display = "none";
    });

    tabRegister.addEventListener("click", () => {
      tabRegister.style.background = "var(--bg-surface-elevated)";
      tabRegister.style.color = "white";
      tabLogin.style.background = "transparent";
      tabLogin.style.color = "var(--text-muted)";
      formRegister.style.display = "block";
      formLogin.style.display = "none";
    });
  }

  // Handle Login Submit
  if (formLogin) {
    formLogin.addEventListener("submit", async (e) => {
      e.preventDefault();
      const email = document.getElementById("login-email").value.trim();
      const password = document.getElementById("login-password").value;
      try {
        const res = await apiRequest("/api/auth/login", "POST", { email, password });
        handleAuthSuccess(res);
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  }

  // Handle Register Submit
  if (formRegister) {
    formRegister.addEventListener("submit", async (e) => {
      e.preventDefault();
      const full_name = document.getElementById("reg-name").value.trim();
      const email = document.getElementById("reg-email").value.trim();
      const password = document.getElementById("reg-password").value;
      try {
        const res = await apiRequest("/api/auth/register", "POST", { full_name, email, password });
        handleAuthSuccess(res);
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  }

  // Handle Quick Demo User Login
  if (btnDemoUser) {
    btnDemoUser.addEventListener("click", async () => {
      try {
        const res = await apiRequest("/api/auth/demo-login?role=user", "POST");
        handleAuthSuccess(res);
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  }

  // Handle Quick Demo Admin Login
  if (btnDemoAdmin) {
    btnDemoAdmin.addEventListener("click", async () => {
      try {
        const res = await apiRequest("/api/auth/demo-login?role=admin", "POST");
        handleAuthSuccess(res);
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  }

  // Handle Logout
  if (btnLogout) {
    btnLogout.addEventListener("click", () => {
      localStorage.removeItem("nutrifit_token");
      localStorage.removeItem("nutrifit_user");
      state.token = null;
      state.user = null;
      state.profile = null;
      document.getElementById("sidebar").style.display = "none";
      document.getElementById("main-top-header").style.display = "none";
      document.querySelector(".bottom-nav").style.display = "none";
      switchView("auth");
      showToast("Logged out successfully.", "info");
    });
  }

  // Initial App Session Check
  checkSession();
});

async function handleAuthSuccess(res) {
  state.token = res.access_token;
  state.user = {
    id: res.user_id,
    email: res.email,
    full_name: res.full_name,
    role: res.role
  };
  localStorage.setItem("nutrifit_token", res.access_token);
  localStorage.setItem("nutrifit_user", JSON.stringify(state.user));

  showToast(`Welcome, ${res.full_name}!`, "success");
  await initializeUserApp(res.has_profile);
}

async function checkSession() {
  if (!state.token) {
    document.getElementById("sidebar").style.display = "none";
    document.getElementById("main-top-header").style.display = "none";
    document.querySelector(".bottom-nav").style.display = "none";
    switchView("auth");
    return;
  }

  try {
    const me = await apiRequest("/api/auth/me");
    state.user = me;
    await initializeUserApp(me.has_profile);
  } catch (err) {
    localStorage.removeItem("nutrifit_token");
    state.token = null;
    document.getElementById("sidebar").style.display = "none";
    document.getElementById("main-top-header").style.display = "none";
    document.querySelector(".bottom-nav").style.display = "none";
    switchView("auth");
  }
}

async function initializeUserApp(hasProfile) {
  // Update sidebar user snippet
  document.getElementById("sidebar").style.display = "flex";
  document.getElementById("main-top-header").style.display = "flex";
  if (window.innerWidth <= 768) {
    document.querySelector(".bottom-nav").style.display = "flex";
  }

  const name = state.user.full_name || "Athlete";
  document.getElementById("sidebar-user-name").textContent = name;
  document.getElementById("sidebar-user-avatar").textContent = name.charAt(0).toUpperCase();
  document.getElementById("sidebar-user-role").textContent = state.user.role === "admin" ? "System Admin" : "Athlete Member";
  document.getElementById("header-greeting-text").textContent = `Good Morning, ${name.split(" ")[0]} 👋`;

  // Show/hide admin link
  const adminLink = document.getElementById("nav-admin-link");
  if (adminLink) {
    adminLink.style.display = state.user.role === "admin" ? "block" : "none";
  }

  if (!hasProfile) {
    switchView("onboarding");
  } else {
    try {
      state.profile = await apiRequest("/api/profile");
      document.getElementById("header-goal-tag").textContent = `${state.profile.fitness_goal} (${state.profile.target_weight_kg || state.profile.weight_kg} kg)`;
    } catch (e) {
      console.warn("Could not load profile:", e);
    }
    switchView("dashboard");
  }
}
