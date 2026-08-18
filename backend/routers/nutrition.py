import json
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import User, UserProfile, NutritionPlan, FoodItem
from backend.schemas import RegenerateMealRequest, SubstituteFoodRequest
from backend.routers.auth import get_current_user
from backend.services.ai_service import ai_service

router = APIRouter(prefix="/api/nutrition", tags=["Nutrition Engine & Plans"])

@router.get("/plan/current")
def get_current_nutrition_plan(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    plan = db.query(NutritionPlan).filter(
        NutritionPlan.user_id == current_user.id,
        NutritionPlan.is_active == True
    ).order_by(NutritionPlan.created_at.desc()).first()
    
    profile = current_user.profile
    if not profile:
        raise HTTPException(status_code=400, detail="Please complete profile onboarding first.")
        
    if not plan:
        # Generate plan on demand
        food_items = db.query(FoodItem).all()
        food_db_dicts = [
            {
                "id": f.id,
                "name": f.name,
                "category": f.category,
                "serving_size": f.serving_size,
                "serving_unit": f.serving_unit,
                "calories": f.calories,
                "protein": f.protein,
                "carbs": f.carbs,
                "fat": f.fat,
                "fiber": f.fiber,
                "typical_price_inr": f.typical_price_inr,
                "is_vegetarian": f.is_vegetarian,
                "is_vegan": f.is_vegan,
                "is_eggetarian": f.is_eggetarian,
                "cuisine": f.cuisine,
                "allergens": json.loads(f.allergens) if f.allergens else []
            }
            for f in food_items
        ]
        prof_dict = {
            "full_name": current_user.full_name,
            "target_calories": profile.target_calories,
            "target_protein_g": profile.target_protein_g,
            "target_carbs_g": profile.target_carbs_g,
            "target_fat_g": profile.target_fat_g,
            "target_fiber_g": profile.target_fiber_g,
            "budget_amount": profile.budget_amount,
            "diet_preference": profile.diet_preference,
            "allergies": profile.allergies,
            "currency": profile.currency,
            "currency_symbol": profile.currency_symbol
        }
        res = ai_service.generate_weekly_meal_plan(prof_dict, food_db_dicts)
        plan = NutritionPlan(
            user_id=current_user.id,
            daily_calories=profile.target_calories,
            protein_g=profile.target_protein_g,
            carbs_g=profile.target_carbs_g,
            fat_g=profile.target_fat_g,
            fiber_g=profile.target_fiber_g,
            water_ml=profile.target_water_ml,
            estimated_daily_cost=profile.budget_amount,
            currency=profile.currency,
            plan_data=json.dumps(res.get("weekly_plan", {})),
            is_active=True
        )
        db.add(plan)
        db.commit()
        db.refresh(plan)

    return {
        "id": plan.id,
        "daily_calories": plan.daily_calories,
        "protein_g": plan.protein_g,
        "carbs_g": plan.carbs_g,
        "fat_g": plan.fat_g,
        "fiber_g": plan.fiber_g,
        "water_ml": plan.water_ml,
        "estimated_daily_cost": plan.estimated_daily_cost,
        "currency": plan.currency,
        "currency_symbol": profile.currency_symbol,
        "weekly_plan": json.loads(plan.plan_data),
        "created_at": plan.created_at
    }

@router.post("/plan/generate")
def generate_new_plan(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    profile = current_user.profile
    if not profile:
        raise HTTPException(status_code=400, detail="Please complete profile onboarding first.")
        
    food_items = db.query(FoodItem).all()
    food_db_dicts = [
        {
            "id": f.id,
            "name": f.name,
            "category": f.category,
            "serving_size": f.serving_size,
            "serving_unit": f.serving_unit,
            "calories": f.calories,
            "protein": f.protein,
            "carbs": f.carbs,
            "fat": f.fat,
            "fiber": f.fiber,
            "typical_price_inr": f.typical_price_inr,
            "is_vegetarian": f.is_vegetarian,
            "is_vegan": f.is_vegan,
            "is_eggetarian": f.is_eggetarian,
            "cuisine": f.cuisine,
            "allergens": json.loads(f.allergens) if f.allergens else []
        }
        for f in food_items
    ]
    prof_dict = {
        "full_name": current_user.full_name,
        "target_calories": profile.target_calories,
        "target_protein_g": profile.target_protein_g,
        "target_carbs_g": profile.target_carbs_g,
        "target_fat_g": profile.target_fat_g,
        "target_fiber_g": profile.target_fiber_g,
        "budget_amount": profile.budget_amount,
        "diet_preference": profile.diet_preference,
        "allergies": profile.allergies,
        "currency": profile.currency,
        "currency_symbol": profile.currency_symbol
    }
    res = ai_service.generate_weekly_meal_plan(prof_dict, food_db_dicts)
    
    # Deactivate older plans
    db.query(NutritionPlan).filter(NutritionPlan.user_id == current_user.id).update({"is_active": False})
    
    new_plan = NutritionPlan(
        user_id=current_user.id,
        daily_calories=profile.target_calories,
        protein_g=profile.target_protein_g,
        carbs_g=profile.target_carbs_g,
        fat_g=profile.target_fat_g,
        fiber_g=profile.target_fiber_g,
        water_ml=profile.target_water_ml,
        estimated_daily_cost=profile.budget_amount,
        currency=profile.currency,
        plan_data=json.dumps(res.get("weekly_plan", {})),
        is_active=True
    )
    db.add(new_plan)
    db.commit()
    db.refresh(new_plan)
    
    return {
        "status": "success",
        "message": "Personalized 7-day meal plan generated successfully!",
        "plan_id": new_plan.id,
        "weekly_plan": res.get("weekly_plan")
    }

@router.post("/plan/meal/regenerate")
def regenerate_meal(
    req: RegenerateMealRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    profile = current_user.profile
    if not profile:
        raise HTTPException(status_code=400, detail="Please complete profile onboarding first.")
        
    food_items = db.query(FoodItem).all()
    food_db_dicts = [
        {
            "id": f.id,
            "name": f.name,
            "category": f.category,
            "serving_size": f.serving_size,
            "serving_unit": f.serving_unit,
            "calories": f.calories,
            "protein": f.protein,
            "carbs": f.carbs,
            "fat": f.fat,
            "fiber": f.fiber,
            "typical_price_inr": f.typical_price_inr,
            "is_vegetarian": f.is_vegetarian,
            "is_vegan": f.is_vegan,
            "is_eggetarian": f.is_eggetarian,
            "cuisine": f.cuisine,
            "allergens": json.loads(f.allergens) if f.allergens else []
        }
        for f in food_items
    ]
    
    allergies = json.loads(profile.allergies) if profile.allergies else []
    target_cals = req.target_calories or (profile.target_calories / profile.meals_per_day)
    target_prot = req.target_protein or (profile.target_protein_g / profile.meals_per_day)
    
    new_meal = ai_service.regenerate_single_meal(
        meal_type=req.meal_type,
        target_calories=target_cals,
        target_protein=target_prot,
        diet_preference=profile.diet_preference,
        allergies=allergies,
        food_db=food_db_dicts
    )
    
    return {
        "status": "success",
        "meal_type": req.meal_type,
        "meal": new_meal
    }

@router.post("/substitute")
def substitute_food(
    req: SubstituteFoodRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    profile = current_user.profile
    allergies = json.loads(profile.allergies) if profile and profile.allergies else []
    diet_pref = profile.diet_preference if profile else "Vegetarian"
    
    food_items = db.query(FoodItem).all()
    food_db_dicts = [
        {
            "id": f.id,
            "name": f.name,
            "category": f.category,
            "serving_size": f.serving_size,
            "serving_unit": f.serving_unit,
            "calories": f.calories,
            "protein": f.protein,
            "carbs": f.carbs,
            "fat": f.fat,
            "fiber": f.fiber,
            "typical_price_inr": f.typical_price_inr,
            "is_vegetarian": f.is_vegetarian,
            "is_vegan": f.is_vegan,
            "is_eggetarian": f.is_eggetarian,
            "cuisine": f.cuisine,
            "allergens": json.loads(f.allergens) if f.allergens else []
        }
        for f in food_items
    ]
    
    sub_result = ai_service.suggest_substitution(
        food_name=req.food_name,
        quantity=req.quantity,
        unit=req.unit,
        diet_preference=diet_pref,
        allergies=allergies,
        food_db=food_db_dicts
    )
    return sub_result
