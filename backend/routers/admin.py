import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import User, FoodItem, Recipe, Exercise, FoodLog, WorkoutLog
from backend.routers.auth import get_current_admin

router = APIRouter(prefix="/api/admin", tags=["Admin Portal"])

class UpdatePriceRequest(BaseModel):
    food_id: int
    new_price_inr: float

class CreateFoodItemRequest(BaseModel):
    name: str
    category: str
    serving_size: float = 100.0
    serving_unit: str = "g"
    calories: float
    protein: float = 0.0
    carbs: float = 0.0
    fat: float = 0.0
    fiber: float = 0.0
    typical_price_inr: float = 20.0
    is_vegetarian: bool = True
    is_vegan: bool = False
    is_eggetarian: bool = False
    cuisine: str = "Indian"
    allergens: List[str] = []

@router.get("/stats")
def get_admin_system_stats(
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    users_count = db.query(User).count()
    foods_count = db.query(FoodItem).count()
    recipes_count = db.query(Recipe).count()
    exercises_count = db.query(Exercise).count()
    food_logs_count = db.query(FoodLog).count()
    workout_logs_count = db.query(WorkoutLog).count()
    
    return {
        "total_registered_users": users_count,
        "total_food_items": foods_count,
        "total_recipes": recipes_count,
        "total_exercises": exercises_count,
        "total_meals_logged": food_logs_count,
        "total_workouts_logged": workout_logs_count,
        "system_status": "Healthy / Operational"
    }

@router.put("/food/price")
def update_food_price(
    req: UpdatePriceRequest,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    food = db.query(FoodItem).filter(FoodItem.id == req.food_id).first()
    if not food:
        raise HTTPException(status_code=404, detail="Food item not found.")
        
    old_price = food.typical_price_inr
    food.typical_price_inr = req.new_price_inr
    db.commit()
    
    return {
        "status": "success",
        "message": f"Updated price for '{food.name}' from ₹{old_price} to ₹{req.new_price_inr}.",
        "food_id": food.id,
        "new_price": food.typical_price_inr
    }

@router.post("/food/item")
def create_food_item(
    req: CreateFoodItemRequest,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    new_food = FoodItem(
        name=req.name,
        category=req.category,
        serving_size=req.serving_size,
        serving_unit=req.serving_unit,
        calories=req.calories,
        protein=req.protein,
        carbs=req.carbs,
        fat=req.fat,
        fiber=req.fiber,
        typical_price_inr=req.typical_price_inr,
        is_vegetarian=req.is_vegetarian,
        is_vegan=req.is_vegan,
        is_eggetarian=req.is_eggetarian,
        cuisine=req.cuisine,
        allergens=json.dumps(req.allergens),
        is_verified=True
    )
    db.add(new_food)
    db.commit()
    db.refresh(new_food)
    
    return {
        "status": "success",
        "message": f"Food item '{new_food.name}' created successfully.",
        "food_id": new_food.id
    }

@router.get("/users")
def list_users(
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    users = db.query(User).all()
    return [
        {
            "id": u.id,
            "email": u.email,
            "full_name": u.full_name,
            "role": u.role,
            "has_profile": u.profile is not None,
            "created_at": u.created_at.strftime("%Y-%m-%d %H:%M")
        }
        for u in users
    ]
