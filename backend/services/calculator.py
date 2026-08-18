"""
Deterministic Nutrition & Clinical Fitness Engine for NutriFit AI.
Implements Mifflin-St Jeor BMR, TDEE activity multipliers, safe macro distributions,
and unit conversions according to sports science & clinical nutrition standards.
"""

from typing import Dict, Any, Tuple

# Activity Multipliers (Standard Katch-McArdle / Harris-Benedict revised)
ACTIVITY_MULTIPLIERS = {
    "Sedentary": 1.2,
    "Lightly Active": 1.375,
    "Moderately Active": 1.55,
    "Very Active": 1.725,
    "Extremely Active": 1.9,
}

# Calorie Adjustment Percentages based on Fitness Goal
GOAL_CALORIE_ADJUSTMENTS = {
    "Weight Loss": -0.20,       # 20% safe deficit
    "Lose Weight": -0.20,
    "Fat Loss": -0.18,          # 18% safe deficit with high protein
    "Lose Fat": -0.18,
    "Weight Gain": 0.15,        # 15% surplus
    "Gain Weight": 0.15,
    "Muscle Gain": 0.12,        # 12% lean surplus
    "Build Muscle": 0.12,
    "Body Recomposition": -0.05, # Slight deficit / near maintenance
    "Recomposition": -0.05,
    "Maintenance": 0.0,
    "Maintain Weight": 0.0,
    "General Fitness": 0.0,
    "Improve Fitness": 0.0,
}

# Protein Target per kg based on goal
GOAL_PROTEIN_MULTIPLIER = {
    "Weight Loss": 1.8,
    "Lose Weight": 1.8,
    "Fat Loss": 2.2,          # High protein to preserve lean muscle in deficit
    "Lose Fat": 2.2,
    "Muscle Gain": 2.0,       # Optimal for hypertrophy synthesis
    "Build Muscle": 2.0,
    "Weight Gain": 1.8,
    "Gain Weight": 1.8,
    "Body Recomposition": 2.2,
    "Recomposition": 2.2,
    "Maintenance": 1.6,
    "Maintain Weight": 1.6,
    "General Fitness": 1.6,
    "Improve Fitness": 1.6,
}

# Clinical Absolute Safety Floors
SAFETY_CALORIE_FLOORS = {
    "male": 1500.0,
    "female": 1200.0,
    "other": 1350.0,
}

# Unit Conversion Helpers
def height_to_cm(height_value: float, unit: str = "cm", height_inches: float = 0.0) -> float:
    """Convert height in cm or ft/in to cm."""
    if unit.lower() in ["ft", "feet", "ft/in"]:
        total_inches = (height_value * 12) + height_inches
        return round(total_inches * 2.54, 2)
    return round(float(height_value), 2)

def cm_to_feet_inches(height_cm: float) -> Tuple[int, float]:
    """Convert cm to (feet, inches)."""
    total_inches = height_cm / 2.54
    feet = int(total_inches // 12)
    inches = round(total_inches % 12, 1)
    return feet, inches

def weight_to_kg(weight_value: float, unit: str = "kg") -> float:
    """Convert weight in kg or lb to kg."""
    if unit.lower() in ["lb", "lbs", "pound", "pounds"]:
        return round(weight_value * 0.45359237, 2)
    return round(float(weight_value), 2)

def kg_to_lb(weight_kg: float) -> float:
    """Convert kg to lbs."""
    return round(weight_kg * 2.20462, 2)

def calculate_bmr(weight_kg: float, height_cm: float, age: int, gender: str = "male") -> float:
    """
    Mifflin-St Jeor Equation:
    Men: (10 * weight_kg) + (6.25 * height_cm) - (5 * age) + 5
    Women: (10 * weight_kg) + (6.25 * height_cm) - (5 * age) - 161
    """
    g = gender.lower().strip()
    base = (10.0 * weight_kg) + (6.25 * height_cm) - (5.0 * age)
    
    if g == "male":
        bmr = base + 5.0
    elif g == "female":
        bmr = base - 161.0
    else:
        # Non-binary / Other: midpoint
        bmr = base - 78.0
        
    return round(max(bmr, 800.0), 1)

def calculate_tdee(bmr: float, activity_level: str = "Moderately Active") -> float:
    """Calculate Total Daily Energy Expenditure."""
    multiplier = ACTIVITY_MULTIPLIERS.get(activity_level, 1.55)
    return round(bmr * multiplier, 1)

def calculate_goal_calories(
    tdee: float,
    goal: str = "Weight Loss",
    gender: str = "male",
    weight_kg: float = 70.0
) -> float:
    """
    Calculate target daily calories based on goal with rigorous safety bounds.
    Never allows crash diets below clinical metabolic floors.
    """
    adj = GOAL_CALORIE_ADJUSTMENTS.get(goal, 0.0)
    target = tdee * (1.0 + adj)
    
    # Cap maximum deficit at 750 kcal or 25% of TDEE to prevent metabolic damage
    if adj < 0:
        max_deficit = min(750.0, tdee * 0.25)
        target = max(target, tdee - max_deficit)
    
    # Apply strict gender safety floors
    floor = SAFETY_CALORIE_FLOORS.get(gender.lower().strip(), 1350.0)
    target = max(target, floor)
    
    return round(target, 0)

def calculate_macros(
    calorie_target: float,
    weight_kg: float,
    goal: str = "Weight Loss"
) -> Dict[str, float]:
    """
    Calculate optimal macronutrient targets (Protein, Fat, Carbs, Fiber, Water).
    - Protein: Goal-specific g/kg
    - Fat: 25-30% of total calories (9 kcal/g)
    - Carbs: Remainder of calories (4 kcal/g)
    - Fiber: 14g per 1000 kcal
    - Water: 35ml/kg + 500ml activity adjustment
    """
    # 1. Protein
    protein_mult = GOAL_PROTEIN_MULTIPLIER.get(goal, 1.8)
    protein_g = round(weight_kg * protein_mult, 1)
    protein_cals = protein_g * 4.0
    
    # Ensure protein doesn't exceed 40% of total calories
    if protein_cals > calorie_target * 0.40:
        protein_g = round((calorie_target * 0.35) / 4.0, 1)
        protein_cals = protein_g * 4.0
        
    # 2. Fat (25% of total calories or minimum 0.7g/kg)
    fat_cals = calorie_target * 0.25
    fat_g = round(fat_cals / 9.0, 1)
    min_fat_g = round(weight_kg * 0.7, 1)
    if fat_g < min_fat_g:
        fat_g = min_fat_g
        fat_cals = fat_g * 9.0
        
    # 3. Carbohydrates (Remaining calories / 4)
    remaining_cals = max(0.0, calorie_target - protein_cals - fat_cals)
    carbs_g = round(remaining_cals / 4.0, 1)
    
    # 4. Fiber (14g / 1000 kcal, min 25g, max 45g)
    fiber_g = round((calorie_target / 1000.0) * 14.0, 1)
    fiber_g = max(25.0, min(fiber_g, 45.0))
    
    # 5. Water (35ml per kg + 500ml workout buffer)
    water_ml = round((weight_kg * 35.0) + 500.0, 0)
    
    return {
        "calories": float(calorie_target),
        "protein_g": float(protein_g),
        "carbs_g": float(carbs_g),
        "fat_g": float(fat_g),
        "fiber_g": float(fiber_g),
        "water_ml": float(water_ml)
    }

def calculate_full_nutrition_profile(
    weight_kg: float,
    height_cm: float,
    age: int,
    gender: str,
    activity_level: str,
    goal: str,
    budget_amount: float = 250.0,
    budget_period: str = "daily",
    currency: str = "INR"
) -> Dict[str, Any]:
    """Complete end-to-end deterministic nutrition evaluation."""
    bmr = calculate_bmr(weight_kg, height_cm, age, gender)
    tdee = calculate_tdee(bmr, activity_level)
    goal_calories = calculate_goal_calories(tdee, goal, gender, weight_kg)
    macros = calculate_macros(goal_calories, weight_kg, goal)
    
    # Normalize budget to daily
    daily_budget = budget_amount
    if budget_period.lower() == "weekly":
        daily_budget = round(budget_amount / 7.0, 2)
    elif budget_period.lower() == "monthly":
        daily_budget = round(budget_amount / 30.0, 2)
        
    return {
        "bmr": bmr,
        "tdee": tdee,
        "goal": goal,
        "target_calories": macros["calories"],
        "target_protein_g": macros["protein_g"],
        "target_carbs_g": macros["carbs_g"],
        "target_fat_g": macros["fat_g"],
        "target_fiber_g": macros["fiber_g"],
        "target_water_ml": macros["water_ml"],
        "daily_budget": daily_budget,
        "weekly_budget": round(daily_budget * 7.0, 2),
        "monthly_budget": round(daily_budget * 30.0, 2),
        "currency": currency,
        "safety_disclaimer": "These calculations are based on clinical nutritional science formulas (Mifflin-St Jeor) and are intended for informational fitness purposes. They do not constitute individualized medical prescriptions."
    }

def scale_food_nutrition(
    food_calories_per_100: float,
    food_protein_per_100: float,
    food_carbs_per_100: float,
    food_fat_per_100: float,
    food_fiber_per_100: float,
    food_price_per_100: float,
    quantity: float,
    unit: str = "g",
    serving_size: float = 100.0
) -> Dict[str, float]:
    """
    Deterministic food item scaling based on portion and quantity.
    Units supported: g, kg, ml, piece, cup, tbsp, tsp.
    """
    # Unit multipliers to base serving unit (assumed 100g base)
    unit_lower = unit.lower().strip()
    multiplier = 1.0
    
    if unit_lower in ["g", "grams"]:
        multiplier = quantity / serving_size
    elif unit_lower in ["kg"]:
        multiplier = (quantity * 1000.0) / serving_size
    elif unit_lower in ["ml"]:
        multiplier = quantity / serving_size
    elif unit_lower in ["piece", "pieces", "serving", "servings"]:
        multiplier = quantity * 1.0
    elif unit_lower in ["cup", "cups"]:
        multiplier = quantity * 2.0  # Approx 200g
    elif unit_lower in ["tbsp", "tablespoon", "tablespoons"]:
        multiplier = quantity * 0.15 # Approx 15g
    elif unit_lower in ["tsp", "teaspoon", "teaspoons"]:
        multiplier = quantity * 0.05 # Approx 5g
    else:
        multiplier = quantity / serving_size
        
    return {
        "quantity": float(quantity),
        "unit": unit,
        "calories": round(food_calories_per_100 * multiplier, 1),
        "protein": round(food_protein_per_100 * multiplier, 1),
        "carbs": round(food_carbs_per_100 * multiplier, 1),
        "fat": round(food_fat_per_100 * multiplier, 1),
        "fiber": round(food_fiber_per_100 * multiplier, 1),
        "cost": round(food_price_per_100 * multiplier, 2)
    }
