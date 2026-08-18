# NutriFit AI — Production AI Nutrition & Fitness Platform

[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Python](https://img.shields.io/badge/Python-3.10%20%7C%203.11-3776AB.svg?logo=python&logoColor=white)](https://python.org)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED.svg?logo=docker&logoColor=white)](https://www.docker.com)
[![Tests](https://img.shields.io/badge/Pytest-10%20Passed%20100%25-brightgreen.svg?logo=pytest&logoColor=white)](https://docs.pytest.org)

NutriFit AI is a comprehensive, production-ready, AI-powered health and fitness platform that solves:
> *"What should I eat, how much should I eat, how much should I spend, what workout should I do, and how many calories/macros have I consumed today?"*

Built with a **deterministic clinical calculation core** (Mifflin-St Jeor, TDEE, macro distribution formulas) and a **multi-provider AI layer** (Google Gemini, OpenAI, and smart synthesized rules engine), NutriFit AI provides personalized 7-day nutrition plans, budget meal optimization (INR default with global currency support), an AI camera food scanner with live viewfinder, adaptive workout splits with injury screening, interactive rest timers, and a conversational NutriFit AI Coach.

---

## 🌟 Key Features

### 1. Deterministic Nutrition Engine
- **Mifflin-St Jeor Clinical BMR**: Exact basal metabolic rate computed from height, weight, age, and biological gender.
- **TDEE Multipliers**: Standardized activity scalars (1.2 Sedentary to 1.9 Extremely Active).
- **Goal-Adaptive Targets**: Safe, controlled caloric deficit/surplus boundaries for Weight Loss, Fat Loss, Muscle Gain, Recomposition, and Maintenance.
- **Clinical Safety Floors**: Strict lower bounds (1,200 kcal for women, 1,500 kcal for men) preventing dangerous crash-diet recommendations.
- **Macronutrient Distribution**: High-protein targets (1.6g–2.2g/kg based on goal), healthy fat floors (25–30% of daily calories), complex carbs balance, 14g/1000 kcal fiber targets, and water intake calculations.

### 2. 8-Step Interactive Onboarding Wizard
- **Step 1**: Basic Info (Name, Age, Gender, Height [cm/ft-in], Weight [kg/lb], Target Weight, Timeline) with live unit conversion.
- **Step 2**: Fitness Goal (Lose Weight, Fat Loss, Muscle Gain, Recomposition, Gain Weight, General Fitness).
- **Step 3**: Activity Level (Sedentary, Light, Moderate, Very, Extremely Active + steps goal).
- **Step 4**: Diet Preference (Vegetarian, Non-Vegetarian, Vegan, Eggetarian + Indian, Western, Mixed cuisine).
- **Step 5**: Food Preferences & Allergies (Dairy, Gluten, Peanuts, Soy, Fish, Eggs, Sesame exclusion).
- **Step 6**: Budget Optimization (Daily, Weekly, Monthly budget; default INR ₹ with currency switcher).
- **Step 7**: Meal Preferences (2–6 meals per day).
- **Step 8**: Workout Information & Injury Screening (Experience, Gym/Home/Outdoor, Equipment, Days available, Joint cautions).

### 3. AI Camera Food Scanner (Strict Multi-Stage Pipeline)
```
Live HTML5 Camera / Photo Upload
                ↓
    AI Vision Food Detection
                ↓
   Exact Nutrition DB Lookup
                ↓
Deterministic Portion Scaling & Calculation
                ↓
User Interactive Slider Confirmation
                ↓
       Today's Nutrition Log
```
- Includes disclaimer: *"AI estimate — verify portion size for better accuracy."*
- Allows users to drag portion sliders with real-time recalculation of total calories, protein, carbs, fat, fiber, and estimated cost before logging.

### 4. Smart Budget Meal Planner
- Synthesizes 7-day meal plans matching daily budget limits (e.g. ₹100, ₹150, ₹250, ₹500/day).
- Ranks foods by **Protein-per-Rupee** and nutrient density per unit cost (eggs, soy chunks, dal, chickpeas, curd, oats, chicken, vegetables).
- Single-click **"Regenerate Meal"** and **"Substitute Food"** with mathematical difference calculations.

### 5. Workout Planner & Session Tracker
- Adaptive splits (Push/Pull/Legs, Upper/Lower, Full Body) with warm-up, cool-down, sets, reps, and tempo.
- Automatic injury screening (e.g. replaces squats/deadlifts with joint-friendly movements when knee/back injuries are reported).
- Set-by-set weight × reps tracker.
- Built-in interactive countdown **Rest Timer (90s)** with audio/visual notification.

### 6. Conversational NutriFit AI Coach
- Context-aware chatbot connected to live metrics (current consumed calories, remaining protein, daily budget spent, and workout status).
- Interactive quick prompt chips: *"Can I eat biryani today?"*, *"I only have ₹100 left today"*, *"Short on protein today"*, *"What should I eat for dinner?"*.

### 7. Recipe Library & Admin Portal
- 20+ curated high-protein, budget, and quick recipes with detailed ingredients and step-by-step cooking instructions.
- Admin dashboard to manage the 100+ food database and edit market commodity prices in real time.

---

## 🏗️ Project Structure

```
nutrifit-ai/
├── backend/
│   ├── config.py              # Pydantic environment configuration
│   ├── database.py            # SQLAlchemy engine & session management
│   ├── main.py                # FastAPI app, CORS, static mounts, lifespan auto-seeder
│   ├── models.py              # Relational models (User, Profile, Food, Recipe, Workout, Log, etc.)
│   ├── schemas.py             # Pydantic v2 schemas for request validation & serialization
│   ├── routers/
│   │   ├── admin.py           # Admin stats and in-place food price editor
│   │   ├── auth.py            # JWT authentication, bcrypt hashing, demo logins
│   │   ├── coach.py           # Context-aware AI Coach chatbot
│   │   ├── food.py            # Search, daily tracker, AI camera scanner pipeline
│   │   ├── nutrition.py       # 7-day plan generator, meal regenerator, food substitution
│   │   ├── profile.py         # 8-step onboarding and profile management
│   │   ├── progress.py        # Progress analytics and gamification badges
│   │   ├── recipes.py         # Filterable recipe library
│   │   └── workout.py         # Workout generator, injury filter, set tracker
│   └── services/
│       ├── ai_service.py      # Unified AI provider interface (Gemini / OpenAI / Mock)
│       ├── budget_optimizer.py# Protein-per-rupee ranking and meal synthesis
│       ├── calculator.py      # Deterministic Mifflin-St Jeor BMR, TDEE, macro formulas
│       ├── seed_data.py       # 100+ foods, 30+ exercises, 20+ recipes seed data
│       └── vision_pipeline.py # AI vision scanner pipeline and portion scaling
├── frontend/
│   ├── index.html             # Semantic responsive HTML5 Single Page Application
│   ├── css/
│   │   └── style.css          # Health-tech Glassmorphic design system (Dark/Light mode)
│   └── js/
│       ├── admin.js           # Admin portal and manual food search
│       ├── api.js             # API fetch client, token management, toasts, view router
│       ├── auth.js            # Authentication state and demo logins
│       ├── coach.js           # NutriFit AI Coach chat interface
│       ├── dashboard.js       # Animated SVG calorie ring, macro bars, water and budget meters
│       ├── nutrition.js       # 7-day plan view, single meal regenerator, substitute modal
│       ├── onboarding.js      # 8-step interactive onboarding wizard
│       ├── progress.js        # Chart.js line and bar graphs, achievements grid
│       ├── recipes.js         # Recipe catalog and cooking modal
│       ├── scanner.js         # HTML5 Camera live feed, snapshot, portion sliders
│       └── workout.js         # Workout routines, set logger, countdown rest timer
├── tests/
│   ├── test_api.py            # End-to-end integration test suite
│   └── test_calculator.py     # Deterministic nutrition calculator unit tests
├── Dockerfile                 # Multi-stage production container build
├── docker-compose.yml         # Container orchestration
├── requirements.txt           # Python backend dependencies
├── .env.example               # Environment variables template
├── .env                       # Local environment file
└── README.md                  # Comprehensive platform documentation
```

---

## 🚀 Quick Start Guide

### Prerequisites
- Python 3.10+ (or Docker)

### 1. Clone & Install Dependencies
```bash
cd nutrifit-ai
pip install -r requirements.txt
```

### 2. Run the Application
```bash
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```

Open your browser and navigate to:
**`http://localhost:8000`**

The database (`nutrifit.db`) is automatically initialized and seeded on first startup with:
- 100+ food items & prices in INR
- 30+ exercises with injury cautions
- 20+ curated recipes
- Default demo user (`demo@nutrifit.ai` / `password123`)
- Default admin user (`admin@nutrifit.ai` / `admin123`)

---

## 🧪 Running Automated Tests

Run the complete test suite with verbose output:
```bash
pytest tests/ -v
```

Output:
```
tests/test_api.py::test_health_check PASSED
tests/test_api.py::test_auth_and_onboarding_lifecycle PASSED
tests/test_api.py::test_admin_portal_access PASSED
tests/test_calculator.py::test_bmr_calculation PASSED
tests/test_calculator.py::test_tdee_calculation PASSED
tests/test_calculator.py::test_calorie_safety_floors PASSED
tests/test_calculator.py::test_macro_distribution PASSED
tests/test_calculator.py::test_unit_conversions PASSED
tests/test_calculator.py::test_food_scaling PASSED
tests/test_calculator.py::test_budget_optimizer PASSED
======================= 10 passed in 1.86s =======================
```

---

## 🐳 Docker Deployment

### Using Docker Compose
```bash
docker-compose up -d --build
```
Access the application at `http://localhost:8000`.

---

## ⚙️ AI Provider Configuration

NutriFit AI features a pluggable AI provider architecture:

| Environment Variable | Options | Description |
| :--- | :--- | :--- |
| `AI_PROVIDER` | `mock` (default), `gemini`, `openai` | Select active AI engine |
| `GEMINI_API_KEY` | `AIzaSy...` | Google Gemini API Key |
| `GEMINI_MODEL` | `gemini-1.5-flash` | Gemini model name |
| `OPENAI_API_KEY` | `sk-...` | OpenAI API Key |
| `OPENAI_MODEL` | `gpt-4o-mini` | OpenAI model name |

When `AI_PROVIDER=mock`, the platform runs 100% offline with zero external API dependencies, producing intelligent, contextual sports nutrition responses.

---

## 🛡️ Medical & Safety Disclaimer

NutriFit AI is designed for fitness, sports nutrition education, and self-tracking purposes. The caloric estimations and exercise recommendations do not constitute clinical diagnosis or individualized medical prescriptions. Users with eating disorders, pregnancy, cardiac conditions, or underlying medical complications should consult a qualified healthcare professional.
