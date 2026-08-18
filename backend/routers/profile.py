import json
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import User, UserProfile, NutritionPlan, WorkoutPlan, FoodItem, Exercise
from backend.schemas import OnboardingStepData, UserProfileResponse
from backend.routers.auth import get_current_user
from backend.services.calculator import (
    height_to_cm, weight_to_kg, calculate_full_nutrition_profile
)
from backend.services.ai_service import ai_service

router = APIRouter(prefix="/api/profile", tags=["Profile & Onboarding"])

@router.post("/onboarding")
def complete_onboarding(
    data: OnboardingStepData,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # 1. Standardize units to metric
    h_cm = height_to_cm(data.height_value, data.height_unit, data.height_inches)
    w_kg = weight_to_kg(data.weight_value, data.weight_unit)
    target_w_kg = data.target_weight_kg or w_kg
    
    # 2. Deterministic Nutrition Engine
    calc_results = calculate_full_nutrition_profile(
        weight_kg=w_kg,
        height_cm=h_cm,
        age=data.age,
        gender=data.gender,
        activity_level=data.activity_level,
        goal=data.fitness_goal,
        budget_amount=data.budget_amount,
        budget_period=data.budget_period,
        currency=data.currency
    )
    
    # 3. Create or update profile
    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    if not profile:
        profile = UserProfile(user_id=current_user.id)
        db.add(profile)
        
    profile.age = data.age
    profile.gender = data.gender
    profile.height_cm = h_cm
    profile.weight_kg = w_kg
    profile.target_weight_kg = target_w_kg
    profile.timeline_weeks = data.timeline_weeks or 12
    profile.fitness_goal = data.fitness_goal
    profile.activity_level = data.activity_level
    profile.daily_steps_target = data.daily_steps_target
    profile.exercise_frequency_days = data.exercise_frequency_days
    profile.diet_preference = data.diet_preference
    profile.cuisine_preference = data.cuisine_preference
    profile.allergies = json.dumps(data.allergies)
    profile.food_dislikes = json.dumps(data.food_dislikes)
    profile.food_likes = json.dumps(data.food_likes)
    profile.religious_restrictions = data.religious_restrictions
    profile.spicy_preference = data.spicy_preference
    profile.dairy_preference = data.dairy_preference
    profile.budget_amount = data.budget_amount
    profile.budget_period = data.budget_period
    profile.currency = data.currency
    profile.currency_symbol = "₹" if data.currency == "INR" else ("$" if data.currency == "USD" else "€")
    profile.meals_per_day = data.meals_per_day
    profile.workout_experience = data.workout_experience
    profile.workout_location = data.workout_location
    profile.available_equipment = json.dumps(data.available_equipment)
    profile.workout_days_per_week = data.workout_days_per_week
    profile.workout_duration_mins = data.workout_duration_mins
    profile.preferred_workout_style = data.preferred_workout_style
    profile.injury_restrictions = json.dumps(data.injury_restrictions)
    
    # Store computed deterministic targets
    profile.bmr = calc_results["bmr"]
    profile.tdee = calc_results["tdee"]
    profile.target_calories = calc_results["target_calories"]
    profile.target_protein_g = calc_results["target_protein_g"]
    profile.target_carbs_g = calc_results["target_carbs_g"]
    profile.target_fat_g = calc_results["target_fat_g"]
    profile.target_fiber_g = calc_results["target_fiber_g"]
    profile.target_water_ml = calc_results["target_water_ml"]
    
    if data.full_name:
        current_user.full_name = data.full_name
        
    db.commit()
    db.refresh(profile)
    
    # 4. Generate Initial Nutrition & Workout Plans
    # Load food database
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
        "age": profile.age,
        "gender": profile.gender,
        "fitness_goal": profile.fitness_goal,
        "diet_preference": profile.diet_preference,
        "target_calories": profile.target_calories,
        "target_protein_g": profile.target_protein_g,
        "target_carbs_g": profile.target_carbs_g,
        "target_fat_g": profile.target_fat_g,
        "target_fiber_g": profile.target_fiber_g,
        "budget_amount": calc_results["daily_budget"],
        "currency": profile.currency,
        "currency_symbol": profile.currency_symbol,
        "allergies": profile.allergies,
        "workout_experience": profile.workout_experience,
        "workout_location": profile.workout_location,
        "workout_days_per_week": profile.workout_days_per_week,
        "workout_duration_mins": profile.workout_duration_mins,
        "injury_restrictions": profile.injury_restrictions
    }
    
    # Generate weekly nutrition plan
    nutrition_gen = ai_service.generate_weekly_meal_plan(prof_dict, food_db_dicts)
    new_nutri_plan = NutritionPlan(
        user_id=current_user.id,
        daily_calories=profile.target_calories,
        protein_g=profile.target_protein_g,
        carbs_g=profile.target_carbs_g,
        fat_g=profile.target_fat_g,
        fiber_g=profile.target_fiber_g,
        water_ml=profile.target_water_ml,
        estimated_daily_cost=calc_results["daily_budget"],
        currency=profile.currency,
        plan_data=json.dumps(nutrition_gen.get("weekly_plan", {})),
        is_active=True
    )
    db.add(new_nutri_plan)
    
    # Generate workout plan
    exercises = db.query(Exercise).all()
    ex_db_dicts = [
        {
            "id": e.id,
            "name": e.name,
            "category": e.category,
            "equipment_needed": e.equipment_needed,
            "difficulty": e.difficulty,
            "target_muscles": json.loads(e.target_muscles) if e.target_muscles else [],
            "instructions": json.loads(e.instructions) if e.instructions else [],
            "injury_flags": json.loads(e.injury_flags) if e.injury_flags else [],
            "alternative_exercise_names": json.loads(e.alternative_exercise_names) if e.alternative_exercise_names else []
        }
        for e in exercises
    ]
    
    workout_gen = ai_service.generate_workout_routine(prof_dict, ex_db_dicts)
    new_workout_plan = WorkoutPlan(
        user_id=current_user.id,
        split_name=workout_gen["split_name"],
        days_per_week=workout_gen["days_per_week"],
        schedule_data=json.dumps(workout_gen["schedule"]),
        safety_notes=json.dumps(workout_gen.get("safety_warnings", [])),
        is_active=True
    )
    db.add(new_workout_plan)
    db.commit()
    
    return {
        "status": "success",
        "message": "Onboarding completed successfully! Your customized nutrition & workout plans are ready.",
        "calculations": calc_results,
        "has_profile": True
    }

@router.get("", response_model=UserProfileResponse)
def get_user_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found. Please complete onboarding.")
        
    return {
        "id": profile.id,
        "user_id": profile.user_id,
        "age": profile.age,
        "gender": profile.gender,
        "height_cm": profile.height_cm,
        "weight_kg": profile.weight_kg,
        "target_weight_kg": profile.target_weight_kg,
        "timeline_weeks": profile.timeline_weeks,
        "fitness_goal": profile.fitness_goal,
        "activity_level": profile.activity_level,
        "daily_steps_target": profile.daily_steps_target,
        "exercise_frequency_days": profile.exercise_frequency_days,
        "diet_preference": profile.diet_preference,
        "cuisine_preference": profile.cuisine_preference,
        "allergies": json.loads(profile.allergies) if profile.allergies else [],
        "food_dislikes": json.loads(profile.food_dislikes) if profile.food_dislikes else [],
        "food_likes": json.loads(profile.food_likes) if profile.food_likes else [],
        "budget_amount": profile.budget_amount,
        "budget_period": profile.budget_period,
        "currency": profile.currency,
        "currency_symbol": profile.currency_symbol,
        "meals_per_day": profile.meals_per_day,
        "workout_experience": profile.workout_experience,
        "workout_location": profile.workout_location,
        "available_equipment": json.loads(profile.available_equipment) if profile.available_equipment else [],
        "workout_days_per_week": profile.workout_days_per_week,
        "workout_duration_mins": profile.workout_duration_mins,
        "preferred_workout_style": profile.preferred_workout_style,
        "injury_restrictions": json.loads(profile.injury_restrictions) if profile.injury_restrictions else [],
        "bmr": profile.bmr,
        "tdee": profile.tdee,
        "target_calories": profile.target_calories,
        "target_protein_g": profile.target_protein_g,
        "target_carbs_g": profile.target_carbs_g,
        "target_fat_g": profile.target_fat_g,
        "target_fiber_g": profile.target_fiber_g,
        "target_water_ml": profile.target_water_ml
    }
