import pytest
from backend.services.calculator import (
    calculate_bmr,
    calculate_tdee,
    calculate_goal_calories,
    calculate_macros,
    calculate_full_nutrition_profile,
    scale_food_nutrition,
    height_to_cm,
    weight_to_kg
)
from backend.services.budget_optimizer import rank_foods_by_budget_efficiency, optimize_daily_meal_plan_for_budget

def test_bmr_calculation():
    # Male: (10 * 70) + (6.25 * 175) - (5 * 25) + 5 = 700 + 1093.75 - 125 + 5 = 1673.75 -> 1673.8
    male_bmr = calculate_bmr(weight_kg=70.0, height_cm=175.0, age=25, gender="male")
    assert pytest.approx(male_bmr, 0.5) == 1673.8

    # Female: (10 * 60) + (6.25 * 165) - (5 * 28) - 161 = 600 + 1031.25 - 140 - 161 = 1330.25 -> 1330.2
    female_bmr = calculate_bmr(weight_kg=60.0, height_cm=165.0, age=28, gender="female")
    assert pytest.approx(female_bmr, 0.5) == 1330.2

def test_tdee_calculation():
    bmr = 1600.0
    # Sedentary (1.2)
    assert calculate_tdee(bmr, "Sedentary") == 1920.0
    # Moderately Active (1.55)
    assert calculate_tdee(bmr, "Moderately Active") == 2480.0
    # Very Active (1.725)
    assert calculate_tdee(bmr, "Very Active") == 2760.0

def test_calorie_safety_floors():
    # Female safety floor should not go below 1200 kcal
    low_tdee = 1300.0
    cals = calculate_goal_calories(low_tdee, "Weight Loss", "female", weight_kg=50.0)
    assert cals >= 1200.0

    # Male safety floor should not go below 1500 kcal
    cals_male = calculate_goal_calories(1600.0, "Weight Loss", "male", weight_kg=65.0)
    assert cals_male >= 1500.0

def test_macro_distribution():
    macros = calculate_macros(calorie_target=2000.0, weight_kg=70.0, goal="Weight Loss")
    assert macros["calories"] == 2000.0
    assert macros["protein_g"] > 0
    assert macros["carbs_g"] > 0
    assert macros["fat_g"] > 0
    assert macros["fiber_g"] >= 25.0
    assert macros["water_ml"] >= 2500.0

def test_unit_conversions():
    # 5 feet 10 inches = 70 inches * 2.54 = 177.8 cm
    assert height_to_cm(5, "ft", 10) == 177.8
    # 154 lbs = 154 * 0.45359237 = 69.85 kg
    assert weight_to_kg(154, "lb") == 69.85

def test_food_scaling():
    # 100g chicken: 165 cals, 31g protein. 150g should be 247.5 cals, 46.5g protein
    scaled = scale_food_nutrition(
        food_calories_per_100=165.0,
        food_protein_per_100=31.0,
        food_carbs_per_100=0.0,
        food_fat_per_100=3.6,
        food_fiber_per_100=0.0,
        food_price_per_100=32.0,
        quantity=150.0,
        unit="g"
    )
    assert scaled["calories"] == 247.5
    assert scaled["protein"] == 46.5
    assert scaled["cost"] == 48.0

def test_budget_optimizer():
    sample_foods = [
        {"name": "Soy Chunks", "category": "Protein", "typical_price_inr": 18.0, "protein": 52.0, "calories": 345.0, "fiber": 13.0, "is_vegetarian": True, "is_vegan": True, "allergens": ["soy"], "serving_size": 100.0, "serving_unit": "g"},
        {"name": "Whole Milk Curd", "category": "Dairy", "typical_price_inr": 8.0, "protein": 3.5, "calories": 98.0, "fiber": 0.0, "is_vegetarian": True, "is_vegan": False, "allergens": ["dairy"], "serving_size": 100.0, "serving_unit": "g"},
        {"name": "Chicken Breast", "category": "Protein", "typical_price_inr": 35.0, "protein": 31.0, "calories": 165.0, "fiber": 0.0, "is_vegetarian": False, "is_vegan": False, "allergens": [], "serving_size": 100.0, "serving_unit": "g"}
    ]
    
    # Filter for Vegetarian - chicken should be excluded
    ranked_veg = rank_foods_by_budget_efficiency(sample_foods, diet_preference="Vegetarian")
    assert all(f["is_vegetarian"] for f in ranked_veg)
    assert not any(f["name"] == "Chicken Breast" for f in ranked_veg)

    # Filter for Dairy allergy - curd should be excluded
    ranked_no_dairy = rank_foods_by_budget_efficiency(sample_foods, diet_preference="Vegetarian", allergies=["dairy"])
    assert not any(f["name"] == "Whole Milk Curd" for f in ranked_no_dairy)
