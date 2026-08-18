/**
 * NutriFit AI - Workout Planner & Session Tracker
 * Features: Adaptive Routine Splits, Injury Warnings, Set-by-Set Logging & Built-in Rest Timer
 */

let timerInterval = null;
let timerSeconds = 90;
let isTimerRunning = false;

async function loadWorkoutPlan() {
  try {
    const data = await apiRequest("/api/workout/current");
    state.currentWorkoutPlan = data;
    renderWorkoutPlan(data);
  } catch (err) {
    showToast(err.message, "error");
  }
}

function renderWorkoutPlan(plan) {
  document.getElementById("workout-split-title").textContent = `${plan.split_name} (${plan.days_per_week} Days/Week)`;
  const container = document.getElementById("workout-schedule-container");
  if (!container || !plan.schedule) return;

  const schedule = plan.schedule;
  const daysKeys = Object.keys(schedule);

  container.innerHTML = daysKeys.map((dayTitle, dayIdx) => {
    const dayData = schedule[dayTitle];
    const exercises = dayData.exercises || [];

    const exListHtml = exercises.map((ex, exIdx) => {
      return `
        <div class="glass-panel" style="padding: 1.25rem; background: rgba(255,255,255,0.02); border-color: rgba(255,255,255,0.06); margin-bottom: 0.75rem;">
          <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.5rem;">
            <div>
              <strong style="font-size: 1.05rem; color: var(--text-main);">${ex.name}</strong>
              <span class="goal-tag" style="font-size: 0.7rem; margin-left: 6px;">${ex.category} • ${ex.equipment}</span>
            </div>
            <div style="font-family: var(--font-mono); font-weight: 700; color: var(--primary);">
              ${ex.sets} Sets × ${ex.reps} Reps
            </div>
          </div>

          <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 0.5rem; margin-top: 0.75rem;">
            ${Array.from({ length: ex.sets }).map((_, sIdx) => `
              <div style="display: flex; align-items: center; gap: 6px; background: rgba(255,255,255,0.04); padding: 6px 8px; border-radius: 6px; font-size: 0.8rem;">
                <span style="color: var(--text-dim);">S${sIdx + 1}:</span>
                <input type="number" class="form-control" placeholder="kg" style="width: 50px; padding: 2px 4px; font-size: 0.8rem;" value="60">
                <span>×</span>
                <input type="number" class="form-control" placeholder="reps" style="width: 45px; padding: 2px 4px; font-size: 0.8rem;" value="10">
                <input type="checkbox" style="accent-color: var(--primary); cursor: pointer;" title="Mark set done" onchange="onSetComplete(this)">
              </div>
            `).join("")}
          </div>
        </div>
      `;
    }).join("");

    return `
      <div class="glass-panel" style="padding: 1.75rem;">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem;">
          <div>
            <h3 style="font-size: 1.25rem; font-weight: 800;">${dayTitle}</h3>
            <p style="color: var(--text-muted); font-size: 0.85rem;">Focus: ${dayData.focus} • Est. ${dayData.estimated_duration_mins || 45} mins</p>
          </div>
          <button class="btn btn-primary btn-sm" onclick="finishWorkoutSession('${dayTitle.replace(/'/g, "\\'")}', ${exercises.length})">
            <i class="fa-solid fa-circle-check"></i> Log Day Completed
          </button>
        </div>

        <div style="font-size: 0.8rem; color: var(--secondary); margin-bottom: 1rem;">
          <i class="fa-solid fa-person-running"></i> <strong>Warm-up:</strong> ${dayData.warmup || '5 mins dynamic movements'}
        </div>

        <div>
          ${exListHtml}
        </div>
      </div>
    `;
  }).join("");
}

function onSetComplete(checkbox) {
  if (checkbox.checked) {
    showToast("Set crushed! 90s Rest timer starting... 💪", "success");
    startRestTimer(90);
  }
}

async function finishWorkoutSession(dayTitle, exCount) {
  try {
    const res = await apiRequest("/api/workout/log", "POST", {
      day_name: dayTitle,
      exercises: [],
      duration_mins: 45,
      calories_burned: 280.0
    });
    showToast(res.message, "success");
    loadDashboard();
  } catch (err) {
    showToast(err.message, "error");
  }
}

function startRestTimer(seconds = 90) {
  clearInterval(timerInterval);
  timerSeconds = seconds;
  isTimerRunning = true;
  updateTimerDisplay();

  const toggleBtn = document.getElementById("btn-timer-toggle");
  if (toggleBtn) {
    toggleBtn.innerHTML = '<i class="fa-solid fa-pause"></i> Pause';
  }

  timerInterval = setInterval(() => {
    timerSeconds--;
    if (timerSeconds <= 0) {
      clearInterval(timerInterval);
      isTimerRunning = false;
      timerSeconds = 0;
      updateTimerDisplay();
      if (toggleBtn) toggleBtn.innerHTML = '<i class="fa-solid fa-play"></i> Start 90s';
      showToast("⏰ Rest Time Over! Start next set!", "info");
    } else {
      updateTimerDisplay();
    }
  }, 1000);
}

function updateTimerDisplay() {
  const display = document.getElementById("rest-timer-display");
  if (!display) return;
  const mins = Math.floor(timerSeconds / 60);
  const secs = timerSeconds % 60;
  display.textContent = `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
}

document.addEventListener("DOMContentLoaded", () => {
  const btnToggle = document.getElementById("btn-timer-toggle");
  const btnReset = document.getElementById("btn-timer-reset");
  const btnRegenWorkout = document.getElementById("btn-regenerate-workout");

  if (btnToggle) {
    btnToggle.addEventListener("click", () => {
      if (isTimerRunning) {
        clearInterval(timerInterval);
        isTimerRunning = false;
        btnToggle.innerHTML = '<i class="fa-solid fa-play"></i> Resume';
      } else {
        startRestTimer(timerSeconds > 0 ? timerSeconds : 90);
      }
    });
  }

  if (btnReset) {
    btnReset.addEventListener("click", () => {
      clearInterval(timerInterval);
      isTimerRunning = false;
      timerSeconds = 90;
      updateTimerDisplay();
      if (btnToggle) btnToggle.innerHTML = '<i class="fa-solid fa-play"></i> Start 90s';
    });
  }

  if (btnRegenWorkout) {
    btnRegenWorkout.addEventListener("click", async () => {
      btnRegenWorkout.disabled = true;
      btnRegenWorkout.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Synthesizing...';
      try {
        const res = await apiRequest("/api/workout/generate", "POST");
        showToast("AI Workout routine updated!", "success");
        loadWorkoutPlan();
      } catch (err) {
        showToast(err.message, "error");
      } finally {
        btnRegenWorkout.disabled = false;
        btnRegenWorkout.innerHTML = '<i class="fa-solid fa-arrows-rotate"></i> Regenerate Routine';
      }
    });
  }
});

// Global exports
window.loadWorkoutPlan = loadWorkoutPlan;
window.finishWorkoutSession = finishWorkoutSession;
window.onSetComplete = onSetComplete;
