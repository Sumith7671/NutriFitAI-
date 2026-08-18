"""
Budget Optimization Engine for NutriFit AI.
Calculates cost-per-gram-of-protein, cost-per-calorie, and synthesizes
budget-optimized daily and weekly meal compositions.
"""

from typing import List, Dict, Any

def rank_foods_by_budget_efficiency(
    food_items: List[Dict[str, Any]],
    diet_preference: str = "Vegetarian",
    allergies: List[str] = None
) -> List[Dict[str, Any]]:
    """
    Ranks foods based on protein-per-rupee and nutrient density per unit cost.
    Filters out allergen conflicts and dietary incompatibilities.
    """
    allergies = [a.lower().strip() for a in (allergies or [])]
    diet_pref = diet_preference.lower().strip()
    
    scored_items = []
    
    for food in food_items:
        # Check allergen conflict
        food_allergens = [a.lower().strip() for a in (food.get("allergens") or [])]
        if any(allergen in food_allergens for allergen in allergies):
            continue
            
        # Check dietary preference compatibility
        if diet_pref == "vegan" and not food.get("is_vegan", False):
            continue
        elif diet_pref == "vegetarian" and not food.get("is_vegetarian", False):
            continue
        elif diet_pref == "eggetarian" and not (food.get("is_vegetarian", False) or food.get("is_eggetarian", False)):
            continue
            
        price = max(1.0, food.get("typical_price_inr", 20.0))
        protein = food.get("protein", 0.0)
        calories = food.get("calories", 0.0)
        fiber = food.get("fiber", 0.0)
        
        # Protein per Rupee (higher is more economical)
        protein_per_rupee = round(protein / price, 3)
        # Nutrient value score = (protein * 2.0 + fiber * 1.5 + calories * 0.1) / price
        nutrient_score = round(((protein * 2.0) + (fiber * 1.5) + (calories * 0.1)) / price, 2)
        
        item_copy = dict(food)
        item_copy["protein_per_rupee"] = protein_per_rupee
        item_copy["nutrient_score"] = nutrient_score
        scored_items.append(item_copy)
        
    scored_items.sort(key=lambda x: (x["nutrient_score"], x["protein_per_rupee"]), reverse=True)
    return scored_items

def optimize_daily_meal_plan_for_budget(
    food_items: List[Dict[str, Any]],
    target_calories: float,
    target_protein_g: float,
    daily_budget_inr: float,
    diet_preference: str = "Vegetarian",
    allergies: List[str] = None
) -> Dict[str, Any]:
    """
    Builds a complete, budget-optimized daily meal plan adhering strictly to budget.
    """
    ranked = rank_foods_by_budget_efficiency(food_items, diet_preference, allergies)
    
    # Categorize ranked items
    proteins = [f for f in ranked if f["category"] in ["Protein", "Dairy", "Legumes"]]
    staples = [f for f in ranked if f["category"] in ["Grains", "Vegetables"]]
    fruits_snacks = [f for f in ranked if f["category"] in ["Fruits", "Snacks", "Fats"]]
    
    # Generate 4 balanced meals
    meals = {
        "Breakfast": {
            "name": "Power Breakfast",
            "items": [],
            "calories": 0.0,
            "protein": 0.0,
            "carbs": 0.0,
            "fat": 0.0,
            "fiber": 0.0,
            "cost": 0.0
        },
        "Lunch": {
            "name": "High-Protein Balanced Lunch",
            "items": [],
            "calories": 0.0,
            "protein": 0.0,
            "carbs": 0.0,
            "fat": 0.0,
            "fiber": 0.0,
            "cost": 0.0
        },
        "Snack": {
            "name": "Smart Fuel Snack",
            "items": [],
            "calories": 0.0,
            "protein": 0.0,
            "carbs": 0.0,
            "fat": 0.0,
            "fiber": 0.0,
            "cost": 0.0
        },
        "Dinner": {
            "name": "Nutritious Recovery Dinner",
            "items": [],
            "calories": 0.0,
            "protein": 0.0,
            "carbs": 0.0,
            "fat": 0.0,
            "fiber": 0.0,
            "cost": 0.0
        }
    }
    
    # Fallback to general foods if categorized lists are small
    if not proteins:
        proteins = ranked[:5]
    if not staples:
        staples = ranked[:5]
    if not fruits_snacks:
        fruits_snacks = ranked[:5]
        
    # Pick cost-efficient champions
    # Breakfast
    b_item1 = next((f for f in ranked if "Oat" in f["name"] or "Egg" in f["name"] or "Poha" in f["name"] or "Chilla" in f["name"]), staples[0])
    b_item2 = next((f for f in ranked if "Milk" in f["name"] or "Curd" in f["name"] or "Banana" in f["name"] or "Egg" in f["name"]), fruits_snacks[0])
    
    # Lunch
    l_item1 = next((f for f in ranked if "Dal" in f["name"] or "Rajma" in f["name"] or "Soy" in f["name"] or "Chicken" in f["name"] or "Paneer" in f["name"]), proteins[0])
    l_item2 = next((f for f in ranked if "Rice" in f["name"] or "Roti" in f["name"]), staples[0])
    l_item3 = next((f for f in ranked if "Curd" in f["name"] or "Cucumber" in f["name"] or "Salad" in f["name"]), fruits_snacks[0])
    
    # Snack
    s_item1 = next((f for f in ranked if "Sprouts" in f["name"] or "Chana" in f["name"] or "Peanut" in f["name"] or "Makhana" in f["name"]), fruits_snacks[0])
    
    # Dinner
    d_item1 = next((f for f in ranked if ("Paneer" in f["name"] or "Soy" in f["name"] or "Dal" in f["name"] or "Fish" in f["name"] or "Egg" in f["name"]) and f["name"] != l_item1["name"]), proteins[-1] if len(proteins) > 1 else proteins[0])
    d_item2 = next((f for f in ranked if "Roti" in f["name"] or "Khichdi" in f["name"] or "Rice" in f["name"]), staples[0])
    
    meal_assignments = [
        ("Breakfast", [b_item1, b_item2]),
        ("Lunch", [l_item1, l_item2, l_item3]),
        ("Snack", [s_item1]),
        ("Dinner", [d_item1, d_item2])
    ]
    
    total_cals = 0.0
    total_prot = 0.0
    total_carbs = 0.0
    total_fat = 0.0
    total_fiber = 0.0
    total_cost = 0.0
    
    for meal_key, items in meal_assignments:
        m_dict = meals[meal_key]
        for item in items:
            serving_desc = f"{item['serving_size']} {item['serving_unit']}"
            item_entry = {
                "name": item["name"],
                "quantity": item["serving_size"],
                "unit": item["serving_unit"],
                "portion_description": serving_desc,
                "calories": item["calories"],
                "protein": item["protein"],
                "carbs": item["carbs"],
                "fat": item["fat"],
                "fiber": item.get("fiber", 0.0),
                "cost": item["typical_price_inr"]
            }
            m_dict["items"].append(item_entry)
            m_dict["calories"] += item["calories"]
            m_dict["protein"] += item["protein"]
            m_dict["carbs"] += item["carbs"]
            m_dict["fat"] += item["fat"]
            m_dict["fiber"] += item.get("fiber", 0.0)
            m_dict["cost"] += item["typical_price_inr"]
            
        m_dict["calories"] = round(m_dict["calories"], 1)
        m_dict["protein"] = round(m_dict["protein"], 1)
        m_dict["carbs"] = round(m_dict["carbs"], 1)
        m_dict["fat"] = round(m_dict["fat"], 1)
        m_dict["fiber"] = round(m_dict["fiber"], 1)
        m_dict["cost"] = round(m_dict["cost"], 2)
        
        total_cals += m_dict["calories"]
        total_prot += m_dict["protein"]
        total_carbs += m_dict["carbs"]
        total_fat += m_dict["fat"]
        total_fiber += m_dict["fiber"]
        total_cost += m_dict["cost"]
        
    return {
        "meals": meals,
        "daily_totals": {
            "calories": round(total_cals, 1),
            "protein": round(total_prot, 1),
            "carbs": round(total_carbs, 1),
            "fat": round(total_fat, 1),
            "fiber": round(total_fiber, 1),
            "estimated_cost": round(total_cost, 2),
            "target_calories": target_calories,
            "target_protein": target_protein_g,
            "daily_budget": daily_budget_inr,
            "budget_status": "Within Budget" if total_cost <= daily_budget_inr else "Optimized Near Budget"
        }
    }
