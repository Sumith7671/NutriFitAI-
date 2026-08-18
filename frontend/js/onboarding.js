/**
 * NutriFit AI - 8-Step Interactive Onboarding Wizard
 */

let currentStep = 1;
const totalSteps = 8;

const wizardState = {
  gender: "male",
  goal: "Weight Loss",
  activity: "Moderately Active",
  diet: "Vegetarian",
  allergies: [],
  injuries: [],
  meals: 4
};

document.addEventListener("DOMContentLoaded", () => {
  const btnPrev = document.getElementById("wizard-prev-btn");
  const btnNext = document.getElementById("wizard-next-btn");
  const btnSubmit = document.getElementById("wizard-submit-btn");

  // Multi-choice Option Cards Click Handler
  document.querySelectorAll(".choice-card").forEach(card => {
    card.addEventListener("click", () => {
      const group = card.getAttribute("data-group");
      const val = card.getAttribute("data-val");

      if (group === "allergy") {
        // Multi-select for allergies
        card.classList.toggle("selected");
        if (card.classList.contains("selected")) {
          if (!wizardState.allergies.includes(val)) wizardState.allergies.push(val);
        } else {
          wizardState.allergies = wizardState.allergies.filter(a => a !== val);
        }
      } else if (group === "injury") {
        // Multi-select for injuries
        card.classList.toggle("selected");
        if (card.classList.contains("selected")) {
          if (!wizardState.injuries.includes(val)) wizardState.injuries.push(val);
        } else {
          wizardState.injuries = wizardState.injuries.filter(i => i !== val);
        }
      } else {
        // Single select for other groups
        document.querySelectorAll(`.choice-card[data-group="${group}"]`).forEach(c => c.classList.remove("selected"));
        card.classList.add("selected");
        wizardState[group] = val;
      }
    });
  });

  // Next Step
  if (btnNext) {
    btnNext.addEventListener("click", () => {
      if (currentStep < totalSteps) {
        currentStep++;
        updateWizardUI();
      }
    });
  }

  // Previous Step
  if (btnPrev) {
    btnPrev.addEventListener("click", () => {
      if (currentStep > 1) {
        currentStep--;
        updateWizardUI();
      }
    });
  }

  // Submit Final Onboarding
  if (btnSubmit) {
    btnSubmit.addEventListener("click", async () => {
      btnSubmit.disabled = true;
      btnSubmit.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Synthesizing Clinical Plan...';

      const payload = {
        full_name: document.getElementById("ob-name").value.trim() || "Athlete",
        age: parseInt(document.getElementById("ob-age").value) || 25,
        gender: wizardState.gender || "male",
        height_value: parseFloat(document.getElementById("ob-height").value) || 175.0,
        height_unit: "cm",
        weight_value: parseFloat(document.getElementById("ob-weight").value) || 70.0,
        weight_unit: "kg",
        target_weight_kg: parseFloat(document.getElementById("ob-target-weight").value) || 65.0,
        timeline_weeks: parseInt(document.getElementById("ob-timeline").value) || 12,
        fitness_goal: wizardState.goal || "Weight Loss",
        activity_level: wizardState.activity || "Moderately Active",
        daily_steps_target: parseInt(document.getElementById("ob-steps").value) || 8000,
        exercise_frequency_days: parseInt(document.getElementById("ob-freq").value) || 4,
        diet_preference: wizardState.diet || "Vegetarian",
        cuisine_preference: document.getElementById("ob-cuisine").value || "Indian",
        allergies: wizardState.allergies,
        spicy_preference: document.getElementById("ob-spice").value || "Medium",
        religious_restrictions: document.getElementById("ob-religious").value || "None",
        budget_amount: parseFloat(document.getElementById("ob-budget-val").value) || 250.0,
        budget_period: document.getElementById("ob-budget-period").value || "daily",
        currency: document.getElementById("ob-currency").value || "INR",
        meals_per_day: parseInt(wizardState.meals) || 4,
        workout_experience: document.getElementById("ob-exp").value || "Beginner",
        workout_location: document.getElementById("ob-location").value || "Gym",
        available_equipment: ["Dumbbells", "Barbell"],
        workout_days_per_week: parseInt(document.getElementById("ob-freq").value) || 4,
        workout_duration_mins: 45,
        preferred_workout_style: "Hypertrophy",
        injury_restrictions: wizardState.injuries
      };

      try {
        const res = await apiRequest("/api/profile/onboarding", "POST", payload);
        showToast(res.message, "success");
        state.profile = await apiRequest("/api/profile");
        document.getElementById("header-goal-tag").textContent = `${state.profile.fitness_goal} (${state.profile.target_weight_kg || state.profile.weight_kg} kg)`;
        switchView("dashboard");
      } catch (err) {
        showToast(err.message, "error");
      } finally {
        btnSubmit.disabled = false;
        btnSubmit.innerHTML = '<i class="fa-solid fa-wand-magic-sparkles"></i> Generate AI Plan';
      }
    });
  }
});

function updateWizardUI() {
  const stepTitles = [
    "Step 1 — Basic Information",
    "Step 2 — Fitness Goal",
    "Step 3 — Activity Level",
    "Step 4 — Diet Preference",
    "Step 5 — Allergies & Food Preferences",
    "Step 6 — Daily Food Budget",
    "Step 7 — Meal Preferences",
    "Step 8 — Workout Info & Injury Screen"
  ];

  document.getElementById("wizard-title").textContent = stepTitles[currentStep - 1];
  document.getElementById("wizard-step-indicator").textContent = `Step ${currentStep} of ${totalSteps}`;

  // Update dots
  document.querySelectorAll(".wizard-step-dot").forEach((dot, index) => {
    const stepNum = index + 1;
    dot.classList.remove("active", "completed");
    if (stepNum < currentStep) {
      dot.classList.add("completed");
    } else if (stepNum === currentStep) {
      dot.classList.add("active");
    }
  });

  // Hide/Show page divs
  for (let i = 1; i <= totalSteps; i++) {
    const page = document.getElementById(`wizard-step-${i}`);
    if (page) page.style.display = (i === currentStep) ? "block" : "none";
  }

  // Button Visibility
  const btnPrev = document.getElementById("wizard-prev-btn");
  const btnNext = document.getElementById("wizard-next-btn");
  const btnSubmit = document.getElementById("wizard-submit-btn");

  btnPrev.style.display = currentStep > 1 ? "inline-flex" : "none";
  btnNext.style.display = currentStep < totalSteps ? "inline-flex" : "none";
  btnSubmit.style.display = currentStep === totalSteps ? "inline-flex" : "none";
}
