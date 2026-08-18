/**
 * NutriFit AI - AI Camera Food Scanner Controller
 * Implements Live Camera Feed, Snapshot Analysis, Interactive Portion Sliders & Dynamic Macro Recalculation
 */

let videoStream = null;
let currentScannedItems = [];
let uploadedImagePath = null;

document.addEventListener("DOMContentLoaded", () => {
  const btnStartCam = document.getElementById("btn-start-camera");
  const btnSnapCam = document.getElementById("btn-snap-camera");
  const fileInput = document.getElementById("scanner-file-input");
  const btnDemoScan = document.getElementById("btn-demo-scan");
  const btnConfirmScan = document.getElementById("btn-confirm-scan-log");

  // 1. Live Camera Feed
  if (btnStartCam) {
    btnStartCam.addEventListener("click", async () => {
      const video = document.getElementById("camera-feed");
      const previewImg = document.getElementById("captured-preview-img");
      const placeholder = document.getElementById("camera-placeholder-text");

      try {
        videoStream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: "environment", width: { ideal: 1280 }, height: { ideal: 720 } }
        });
        video.srcObject = videoStream;
        video.style.display = "block";
        previewImg.style.display = "none";
        placeholder.style.display = "none";

        btnStartCam.style.display = "none";
        btnSnapCam.style.display = "inline-flex";
        showToast("Live camera active! Position your plate in frame.", "info");
      } catch (err) {
        console.warn("Camera access failed or permission denied:", err);
        showToast("Camera access unavailable. You can upload a photo or use the Test Sample Thali.", "info");
      }
    });
  }

  // 2. Snap Photo from Video
  if (btnSnapCam) {
    btnSnapCam.addEventListener("click", () => {
      const video = document.getElementById("camera-feed");
      const previewImg = document.getElementById("captured-preview-img");

      const canvas = document.createElement("canvas");
      canvas.width = video.videoWidth || 640;
      canvas.height = video.videoHeight || 480;
      const ctx = canvas.getContext("2d");
      ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

      const base64Data = canvas.toDataURL("image/jpeg", 0.85);
      previewImg.src = base64Data;
      previewImg.style.display = "block";
      video.style.display = "none";

      // Stop camera stream
      if (videoStream) {
        videoStream.getTracks().forEach(track => track.stop());
        videoStream = null;
      }
      btnSnapCam.style.display = "none";
      btnStartCam.style.display = "inline-flex";

      // Process image
      processScannedImageData(base64Data, "webcam_snap.jpg");
    });
  }

  // 3. File Upload Handler
  if (fileInput) {
    fileInput.addEventListener("change", async (e) => {
      const file = e.target.files[0];
      if (!file) return;

      const previewImg = document.getElementById("captured-preview-img");
      const placeholder = document.getElementById("camera-placeholder-text");
      const video = document.getElementById("camera-feed");

      const reader = new FileReader();
      reader.onload = (event) => {
        previewImg.src = event.target.result;
        previewImg.style.display = "block";
        if (video) video.style.display = "none";
        if (placeholder) placeholder.style.display = "none";
      };
      reader.readAsDataURL(file);

      // Upload file directly
      const formData = new FormData();
      formData.append("file", file);
      processScannedFormData(formData);
    });
  }

  // 4. Test Sample Thali Button
  if (btnDemoScan) {
    btnDemoScan.addEventListener("click", () => {
      const previewImg = document.getElementById("captured-preview-img");
      const placeholder = document.getElementById("camera-placeholder-text");
      const video = document.getElementById("camera-feed");

      // Set sample food placeholder
      previewImg.src = "https://images.unsplash.com/photo-1546833999-b9f581a1996d?w=800&auto=format&fit=crop&q=80";
      previewImg.style.display = "block";
      if (video) video.style.display = "none";
      if (placeholder) placeholder.style.display = "none";

      const formData = new FormData();
      formData.append("hint", "thali");
      processScannedFormData(formData);
    });
  }

  // 5. Confirm & Add to Today's Log
  if (btnConfirmScan) {
    btnConfirmScan.addEventListener("click", async () => {
      if (!currentScannedItems || currentScannedItems.length === 0) {
        showToast("No detected food items to log.", "error");
        return;
      }

      btnConfirmScan.disabled = true;
      btnConfirmScan.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Logging Meals...';

      const targetMealType = document.getElementById("scan-target-meal-type").value;
      const itemsPayload = currentScannedItems.map(item => ({
        food_id: item.food_id,
        food_name: item.food_name,
        quantity: item.quantity || item.estimated_quantity,
        unit: item.unit,
        meal_type: targetMealType
      }));

      try {
        const res = await apiRequest("/api/food/confirm-scan", "POST", {
          items: itemsPayload,
          meal_type: targetMealType,
          scanned_image_path: uploadedImagePath
        });

        showToast(res.message, "success");
        // Reset Scanner View
        document.getElementById("scanner-results-box").style.display = "none";
        document.getElementById("captured-preview-img").style.display = "none";
        document.getElementById("camera-placeholder-text").style.display = "block";
        switchView("dashboard");
      } catch (err) {
        showToast(err.message, "error");
      } finally {
        btnConfirmScan.disabled = false;
        btnConfirmScan.innerHTML = '<i class="fa-solid fa-check"></i> Confirm & Add to Today\'s Log';
      }
    });
  }
});

async function processScannedFormData(formData) {
  const laser = document.getElementById("scanner-laser");
  laser.classList.add("scanning");
  showToast("AI Vision analyzing food plate...", "info");

  try {
    const res = await apiRequest("/api/food/scan", "POST", formData, true);
    laser.classList.remove("scanning");
    handleScanResults(res);
  } catch (err) {
    laser.classList.remove("scanning");
    showToast(err.message, "error");
  }
}

async function processScannedImageData(base64Data, filename) {
  const laser = document.getElementById("scanner-laser");
  laser.classList.add("scanning");
  showToast("AI Vision analyzing snapshot...", "info");

  const formData = new FormData();
  formData.append("image_data", base64Data);
  formData.append("hint", "thali");

  try {
    const res = await apiRequest("/api/food/scan", "POST", formData, true);
    laser.classList.remove("scanning");
    handleScanResults(res);
  } catch (err) {
    laser.classList.remove("scanning");
    showToast(err.message, "error");
  }
}

function handleScanResults(res) {
  uploadedImagePath = res.image_url;
  currentScannedItems = res.items || [];
  const resultsBox = document.getElementById("scanner-results-box");
  const itemsList = document.getElementById("scanned-items-list");

  if (currentScannedItems.length === 0) {
    showToast("Food image could not be recognized. Try taking a clearer photo.", "error");
    return;
  }

  showToast(`Identified ${currentScannedItems.length} food items on plate!`, "success");
  resultsBox.style.display = "block";

  renderScannedItemsRows();
  updateScanTotals();
}

function renderScannedItemsRows() {
  const container = document.getElementById("scanned-items-list");
  if (!container) return;

  container.innerHTML = currentScannedItems.map((item, index) => {
    const qty = item.quantity || item.estimated_quantity;
    return `
      <div class="glass-panel" style="padding: 1.25rem; background: rgba(255,255,255,0.02); border-color: rgba(255,255,255,0.06);">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.5rem;">
          <div>
            <strong style="font-size: 1.05rem; color: var(--text-main);">${item.food_name}</strong>
            <span style="font-size: 0.75rem; color: var(--secondary); margin-left: 6px;">(${item.confidence_score || 92}% confidence)</span>
          </div>
          <div style="font-family: var(--font-mono); font-weight: 700; color: var(--primary);" id="item-cals-${index}">
            ${Math.round(item.calories)} kcal
          </div>
        </div>

        <div style="display: grid; grid-template-columns: 1fr 140px; gap: 1rem; align-items: center;">
          <div>
            <label style="font-size: 0.75rem; color: var(--text-muted); display: flex; justify-content: space-between;">
              <span>Portion Adjustment:</span>
              <span id="slider-val-${index}" style="font-weight: 700; color: var(--text-main);">${qty} ${item.unit}</span>
            </label>
            <input type="range" class="form-control" style="padding: 0; height: 6px; cursor: pointer;" 
              min="${item.unit === 'piece' ? 1 : 25}" 
              max="${item.unit === 'piece' ? 6 : 400}" 
              step="${item.unit === 'piece' ? 1 : 10}" 
              value="${qty}" 
              oninput="onPortionSliderChange(${index}, this.value)">
          </div>

          <div style="font-size: 0.75rem; color: var(--text-dim); text-align: right; font-family: var(--font-mono);" id="item-macros-${index}">
            ${Math.round(item.protein)}g P • ${Math.round(item.carbs)}g C • ${Math.round(item.fat)}g F
          </div>
        </div>
      </div>
    `;
  }).join("");
}

function onPortionSliderChange(index, newVal) {
  const item = currentScannedItems[index];
  if (!item) return;

  const numericVal = parseFloat(newVal);
  item.quantity = numericVal;

  // Base 100g or unit scaling
  const baseQty = item.estimated_quantity || 100.0;
  const ratio = numericVal / baseQty;

  item.calories = Math.round(item.calories * (ratio / (item._prevRatio || 1)));
  item.protein = Math.round(item.protein * (ratio / (item._prevRatio || 1)));
  item.carbs = Math.round(item.carbs * (ratio / (item._prevRatio || 1)));
  item.fat = Math.round(item.fat * (ratio / (item._prevRatio || 1)));
  item.cost = (item.cost * (ratio / (item._prevRatio || 1)));
  item._prevRatio = ratio;

  // Update slider label & item numbers
  document.getElementById(`slider-val-${index}`).textContent = `${numericVal} ${item.unit}`;
  document.getElementById(`item-cals-${index}`).textContent = `${Math.round(item.calories)} kcal`;
  document.getElementById(`item-macros-${index}`).textContent = `${Math.round(item.protein)}g P • ${Math.round(item.carbs)}g C • ${Math.round(item.fat)}g F`;

  updateScanTotals();
}

function updateScanTotals() {
  const totalCals = currentScannedItems.reduce((acc, i) => acc + (i.calories || 0), 0);
  const totalProt = currentScannedItems.reduce((acc, i) => acc + (i.protein || 0), 0);
  const totalCarbs = currentScannedItems.reduce((acc, i) => acc + (i.carbs || 0), 0);
  const totalFat = currentScannedItems.reduce((acc, i) => acc + (i.fat || 0), 0);
  const totalCost = currentScannedItems.reduce((acc, i) => acc + (i.cost || 0), 0);

  document.getElementById("scan-total-cals").textContent = `${Math.round(totalCals)} kcal`;
  document.getElementById("scan-total-prot").textContent = `${Math.round(totalProt)} g`;
  document.getElementById("scan-total-carbs").textContent = `${Math.round(totalCarbs)} g`;
  document.getElementById("scan-total-fat").textContent = `${Math.round(totalFat)} g`;
  document.getElementById("scan-total-cost").textContent = `₹${Math.round(totalCost)}`;
}

// Global scope
window.onPortionSliderChange = onPortionSliderChange;
