import pytest
from fastapi.testclient import TestClient
from backend.main import app, seed_database_if_empty
from backend.database import engine, Base

@pytest.fixture(autouse=True)
def setup_database():
    Base.metadata.create_all(bind=engine)
    seed_database_if_empty()
    yield

client = TestClient(app)

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_auth_and_onboarding_lifecycle():
    # 1. Register a new user
    import uuid
    unique_email = f"test_{uuid.uuid4().hex[:6]}@nutrifit.ai"
    reg_resp = client.post("/api/auth/register", json={
        "email": unique_email,
        "password": "strongPassword123",
        "full_name": "Test Athlete"
    })
    assert reg_resp.status_code == 200
    token_data = reg_resp.json()
    token = token_data["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Check profile (should not exist yet)
    prof_check = client.get("/api/profile", headers=headers)
    assert prof_check.status_code == 404

    # 3. Complete onboarding
    onboard_resp = client.post("/api/profile/onboarding", headers=headers, json={
        "full_name": "Test Athlete",
        "age": 26,
        "gender": "male",
        "height_value": 178.0,
        "height_unit": "cm",
        "weight_value": 74.0,
        "weight_unit": "kg",
        "target_weight_kg": 68.0,
        "timeline_weeks": 12,
        "fitness_goal": "Weight Loss",
        "activity_level": "Moderately Active",
        "daily_steps_target": 9000,
        "exercise_frequency_days": 4,
        "diet_preference": "Vegetarian",
        "cuisine_preference": "Indian",
        "allergies": ["peanuts"],
        "budget_amount": 300.0,
        "budget_period": "daily",
        "currency": "INR",
        "meals_per_day": 4,
        "workout_experience": "Beginner",
        "workout_location": "Gym",
        "injury_restrictions": ["Lower Back"]
    })
    assert onboard_resp.status_code == 200
    calc = onboard_resp.json()["calculations"]
    assert calc["bmr"] > 1400
    assert calc["target_calories"] > 1500

    # 4. Check profile (should exist now)
    prof_resp = client.get("/api/profile", headers=headers)
    assert prof_resp.status_code == 200
    assert prof_resp.json()["fitness_goal"] == "Weight Loss"

    # 5. Fetch Nutrition Plan
    plan_resp = client.get("/api/nutrition/plan/current", headers=headers)
    assert plan_resp.status_code == 200
    plan_json = plan_resp.json()
    assert "weekly_plan" in plan_json
    assert "Monday" in plan_json["weekly_plan"]

    # 6. Single Meal Regenerate
    regen_resp = client.post("/api/nutrition/plan/meal/regenerate", headers=headers, json={
        "meal_type": "Breakfast"
    })
    assert regen_resp.status_code == 200
    assert "meal" in regen_resp.json()

    # 7. Food Substitution Engine
    sub_resp = client.post("/api/nutrition/substitute", headers=headers, json={
        "food_name": "Paneer",
        "quantity": 100.0,
        "unit": "g"
    })
    assert sub_resp.status_code == 200
    assert "suggested_substitute" in sub_resp.json()

    # 8. Food Search
    search_resp = client.get("/api/food/search?q=soy")
    assert search_resp.status_code == 200
    assert len(search_resp.json()) > 0

    # 9. Manual Food Log
    log_resp = client.post("/api/food/log", headers=headers, json={
        "food_name": "Soy Chunks (Nutrela)",
        "meal_type": "Lunch",
        "serving_quantity": 50.0,
        "serving_unit": "g"
    })
    assert log_resp.status_code == 200
    entry_id = log_resp.json()["entry_id"]

    # 10. Today's Nutrition Progress
    today_resp = client.get("/api/food/today", headers=headers)
    assert today_resp.status_code == 200
    today_json = today_resp.json()
    assert today_json["calories"]["consumed"] > 0
    assert len(today_json["logged_items"]) >= 1

    # 11. Water Log
    water_resp = client.post("/api/food/water", headers=headers, json={"amount_ml": 250})
    assert water_resp.status_code == 200
    assert water_resp.json()["water_logged_ml"] >= 250

    # 12. AI Camera Scanner pipeline
    scan_resp = client.post("/api/food/scan", headers=headers, data={"hint": "thali"})
    assert scan_resp.status_code == 200
    scan_items = scan_resp.json()["items"]
    assert len(scan_items) > 0

    # 13. Confirm Scan Log
    confirm_resp = client.post("/api/food/confirm-scan", headers=headers, json={
        "items": [
            {"food_name": scan_items[0]["food_name"], "quantity": 150.0, "unit": "g", "meal_type": "Lunch"}
        ],
        "meal_type": "Lunch"
    })
    assert confirm_resp.status_code == 200

    # 14. Workout Routine & Injury Screen
    workout_resp = client.get("/api/workout/current", headers=headers)
    assert workout_resp.status_code == 200
    assert "schedule" in workout_resp.json()

    # 15. Log Workout Session
    w_log_resp = client.post("/api/workout/log", headers=headers, json={
        "day_name": "Upper Body Strength",
        "exercises": [],
        "duration_mins": 45,
        "calories_burned": 260.0
    })
    assert w_log_resp.status_code == 200

    # 16. NutriFit AI Coach Chat
    coach_resp = client.post("/api/coach/chat", headers=headers, json={
        "message": "Can I eat biryani today?"
    })
    assert coach_resp.status_code == 200
    assert "biryani" in coach_resp.json()["reply"].lower()

    # 17. Recipes
    recipes_resp = client.get("/api/recipes")
    assert recipes_resp.status_code == 200
    assert len(recipes_resp.json()) >= 10

    # 18. Delete Food Log
    del_resp = client.delete(f"/api/food/log/{entry_id}", headers=headers)
    assert del_resp.status_code == 200

def test_admin_portal_access():
    # Demo admin login
    admin_login = client.post("/api/auth/demo-login?role=admin")
    assert admin_login.status_code == 200
    admin_token = admin_login.json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # Stats
    stats_resp = client.get("/api/admin/stats", headers=admin_headers)
    assert stats_resp.status_code == 200
    assert stats_resp.json()["total_food_items"] > 50

    # In-place price update
    foods = client.get("/api/food/search?limit=1").json()
    first_food_id = foods[0]["id"]
    price_resp = client.put("/api/admin/food/price", headers=admin_headers, json={
        "food_id": first_food_id,
        "new_price_inr": 99.0
    })
    assert price_resp.status_code == 200
    assert price_resp.json()["new_price"] == 99.0
