import os
import json
import uuid
from datetime import date, datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.orm import Session
from backend.config import settings
from backend.database import get_db
from backend.models import User, UserProfile, FoodItem, DailyNutritionLog, FoodLog
from backend.schemas import (
    LogFoodItemRequest, LogWaterRequest, ConfirmScanRequest
)
from backend.routers.auth import get_current_user
from backend.services.calculator import scale_food_nutrition
from backend.services.vision_pipeline import (
    analyze_food_image_pipeline, recalculate_custom_portions
)

router = APIRouter(prefix="/api/food", tags=["Food Database, Tracker & AI Camera Scanner"])

def get_or_create_daily_log(user_id: int, db: Session, target_date: Optional[date] = None) -> DailyNutritionLog:
    if target_date is None:
        target_date = date.today()
    log = db.query(DailyNutritionLog).filter(
        DailyNutritionLog.user_id == user_id,
        DailyNutritionLog.log_date == target_date
    ).first()
    if not log:
        log = DailyNutritionLog(
            user_id=user_id,
            log_date=target_date,
            total_calories=0.0,
            total_protein=0.0,
            total_carbs=0.0,
            total_fat=0.0,
            total_fiber=0.0,
            water_logged_ml=0.0,
            budget_spent=0.0,
            steps_logged=0,
            workout_completed=False
        )
        db.add(log)
        db.commit()
        db.refresh(log)
    return log

def sync_daily_totals(daily_log: DailyNutritionLog, db: Session):
    """Recomputes aggregate totals from all individual food logs for accuracy."""
    logs = db.query(FoodLog).filter(FoodLog.daily_log_id == daily_log.id).all()
    daily_log.total_calories = round(sum(l.calories for l in logs), 1)
    daily_log.total_protein = round(sum(l.protein for l in logs), 1)
    daily_log.total_carbs = round(sum(l.carbs for l in logs), 1)
    daily_log.total_fat = round(sum(l.fat for l in logs), 1)
    daily_log.total_fiber = round(sum(l.fiber for l in logs), 1)
    daily_log.budget_spent = round(sum(l.cost for l in logs), 2)
    db.commit()
    db.refresh(daily_log)

@router.get("/search")
def search_foods(
    q: Optional[str] = "",
    category: Optional[str] = None,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    query = db.query(FoodItem)
    if q:
        query = query.filter(FoodItem.name.ilike(f"%{q}%"))
    if category and category.lower() != "all":
        query = query.filter(FoodItem.category.ilike(category))
    items = query.limit(limit).all()
    
    return [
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
        for f in items
    ]

@router.get("/today")
def get_today_nutrition(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    daily_log = get_or_create_daily_log(current_user.id, db)
    sync_daily_totals(daily_log, db)
    
    profile = current_user.profile
    target_cals = profile.target_calories if profile else 2000.0
    target_prot = profile.target_protein_g if profile else 140.0
    target_carbs = profile.target_carbs_g if profile else 200.0
    target_fat = profile.target_fat_g if profile else 60.0
    target_fiber = profile.target_fiber_g if profile else 30.0
    target_water = profile.target_water_ml if profile else 3000.0
    budget_target = profile.budget_amount if profile else 250.0
    currency = profile.currency if profile else "INR"
    currency_sym = profile.currency_symbol if profile else "₹"
    
    food_logs = db.query(FoodLog).filter(FoodLog.daily_log_id == daily_log.id).order_by(FoodLog.logged_at.desc()).all()
    
    return {
        "date": daily_log.log_date.isoformat(),
        "calories": {
            "consumed": daily_log.total_calories,
            "target": target_cals,
            "remaining": max(0.0, round(target_cals - daily_log.total_calories, 1)),
            "percentage": round(min(100.0, (daily_log.total_calories / max(1.0, target_cals)) * 100), 1)
        },
        "macros": {
            "protein": {
                "consumed": daily_log.total_protein,
                "target": target_prot,
                "percentage": round(min(100.0, (daily_log.total_protein / max(1.0, target_prot)) * 100), 1)
            },
            "carbs": {
                "consumed": daily_log.total_carbs,
                "target": target_carbs,
                "percentage": round(min(100.0, (daily_log.total_carbs / max(1.0, target_carbs)) * 100), 1)
            },
            "fat": {
                "consumed": daily_log.total_fat,
                "target": target_fat,
                "percentage": round(min(100.0, (daily_log.total_fat / max(1.0, target_fat)) * 100), 1)
            },
            "fiber": {
                "consumed": daily_log.total_fiber,
                "target": target_fiber,
                "percentage": round(min(100.0, (daily_log.total_fiber / max(1.0, target_fiber)) * 100), 1)
            }
        },
        "water": {
            "logged_ml": daily_log.water_logged_ml,
            "target_ml": target_water,
            "percentage": round(min(100.0, (daily_log.water_logged_ml / max(1.0, target_water)) * 100), 1)
        },
        "budget": {
            "spent": daily_log.budget_spent,
            "target": budget_target,
            "remaining": max(0.0, round(budget_target - daily_log.budget_spent, 2)),
            "currency": currency,
            "currency_symbol": currency_sym
        },
        "steps": {
            "logged": daily_log.steps_logged,
            "target": profile.daily_steps_target if profile else 8000
        },
        "workout_completed": daily_log.workout_completed,
        "logs_count": len(food_logs),
        "logged_items": [
            {
                "id": l.id,
                "food_name": l.food_name,
                "meal_type": l.meal_type,
                "quantity": l.serving_quantity,
                "unit": l.serving_unit,
                "calories": l.calories,
                "protein": l.protein,
                "carbs": l.carbs,
                "fat": l.fat,
                "fiber": l.fiber,
                "cost": l.cost,
                "is_scanned": l.is_scanned,
                "logged_at": l.logged_at.strftime("%I:%M %p")
            }
            for l in food_logs
        ]
    }

@router.post("/log")
def log_food_item(
    req: LogFoodItemRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    daily_log = get_or_create_daily_log(current_user.id, db)
    
    # If values are not explicitly supplied, calculate from food database
    cals = req.calories
    prot = req.protein
    carbs = req.carbs
    fat = req.fat
    fiber = req.fiber
    cost = req.cost
    
    if req.food_item_id or (cals is None):
        food_match = None
        if req.food_item_id:
            food_match = db.query(FoodItem).filter(FoodItem.id == req.food_item_id).first()
        if not food_match:
            food_match = db.query(FoodItem).filter(FoodItem.name.ilike(f"%{req.food_name}%")).first()
            
        if food_match:
            scaled = scale_food_nutrition(
                food_calories_per_100=food_match.calories,
                food_protein_per_100=food_match.protein,
                food_carbs_per_100=food_match.carbs,
                food_fat_per_100=food_match.fat,
                food_fiber_per_100=food_match.fiber,
                food_price_per_100=food_match.typical_price_inr,
                quantity=req.serving_quantity,
                unit=req.serving_unit,
                serving_size=food_match.serving_size
            )
            cals = scaled["calories"]
            prot = scaled["protein"]
            carbs = scaled["carbs"]
            fat = scaled["fat"]
            fiber = scaled["fiber"]
            cost = scaled["cost"]
        else:
            cals = cals or 150.0
            prot = prot or 5.0
            carbs = carbs or 20.0
            fat = fat or 3.0
            fiber = fiber or 2.0
            cost = cost or 20.0
            
    new_entry = FoodLog(
        user_id=current_user.id,
        daily_log_id=daily_log.id,
        food_item_id=req.food_item_id,
        food_name=req.food_name,
        meal_type=req.meal_type,
        serving_quantity=req.serving_quantity,
        serving_unit=req.serving_unit,
        calories=cals,
        protein=prot,
        carbs=carbs,
        fat=fat,
        fiber=fiber,
        cost=cost,
        is_scanned=req.is_scanned,
        scanned_image_path=req.scanned_image_path
    )
    db.add(new_entry)
    db.commit()
    db.refresh(new_entry)
    
    sync_daily_totals(daily_log, db)
    
    return {
        "status": "success",
        "message": f"Added {req.food_name} to today's {req.meal_type} log.",
        "entry_id": new_entry.id,
        "daily_calories": daily_log.total_calories
    }

@router.delete("/log/{log_id}")
def delete_food_log(
    log_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    entry = db.query(FoodLog).filter(FoodLog.id == log_id, FoodLog.user_id == current_user.id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="Food log item not found.")
        
    daily_log_id = entry.daily_log_id
    db.delete(entry)
    db.commit()
    
    if daily_log_id:
        daily_log = db.query(DailyNutritionLog).filter(DailyNutritionLog.id == daily_log_id).first()
        if daily_log:
            sync_daily_totals(daily_log, db)
            
    return {"status": "success", "message": "Log item removed successfully."}

@router.post("/water")
def log_water(
    req: LogWaterRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    daily_log = get_or_create_daily_log(current_user.id, db)
    daily_log.water_logged_ml = max(0.0, daily_log.water_logged_ml + req.amount_ml)
    db.commit()
    db.refresh(daily_log)
    return {
        "status": "success",
        "water_logged_ml": daily_log.water_logged_ml,
        "target_water_ml": current_user.profile.target_water_ml if current_user.profile else 3000.0
    }

@router.post("/scan")
async def scan_food_image(
    file: Optional[UploadFile] = File(None),
    image_data: Optional[str] = Form(None),
    hint: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    AI Camera Scanner endpoint.
    Accepts camera photo file or base64 image, runs AI vision identification,
    and scales against deterministic food database.
    """
    image_bytes = None
    saved_rel_path = None
    filename = "camera_capture.jpg"
    
    if file:
        filename = file.filename or "camera_capture.jpg"
        image_bytes = await file.read()
        file_ext = os.path.splitext(filename)[1] or ".jpg"
        unique_name = f"{uuid.uuid4().hex}{file_ext}"
        save_path = os.path.join(settings.UPLOAD_DIR, unique_name)
        with open(save_path, "wb") as f:
            f.write(image_bytes)
        saved_rel_path = f"/uploads/{unique_name}"
    elif image_data:
        # Base64 camera frame
        import base64
        if "base64," in image_data:
            image_data = image_data.split("base64,")[1]
        image_bytes = base64.b64decode(image_data)
        unique_name = f"{uuid.uuid4().hex}.jpg"
        save_path = os.path.join(settings.UPLOAD_DIR, unique_name)
        with open(save_path, "wb") as f:
            f.write(image_bytes)
        saved_rel_path = f"/uploads/{unique_name}"
        
    # Get food db
    all_foods = db.query(FoodItem).all()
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
            "allergens": json.loads(f.allergens) if f.allergens else []
        }
        for f in all_foods
    ]
    
    pipeline_res = analyze_food_image_pipeline(
        image_bytes=image_bytes,
        image_filename=filename,
        food_db=food_db_dicts,
        manual_hint=hint
    )
    pipeline_res["image_url"] = saved_rel_path
    return pipeline_res

@router.post("/confirm-scan")
def confirm_scanned_meal(
    req: ConfirmScanRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Adds verified/adjusted scanned food items into user's daily food log.
    """
    daily_log = get_or_create_daily_log(current_user.id, db)
    all_foods = db.query(FoodItem).all()
    food_dict_map = {f.id: f for f in all_foods}
    
    added_items = []
    
    for item in req.items:
        food_obj = food_dict_map.get(item.food_id) if item.food_id else None
        if not food_obj:
            food_obj = next((f for f in all_foods if item.food_name.lower() in f.name.lower()), None)
            
        if food_obj:
            scaled = scale_food_nutrition(
                food_calories_per_100=food_obj.calories,
                food_protein_per_100=food_obj.protein,
                food_carbs_per_100=food_obj.carbs,
                food_fat_per_100=food_obj.fat,
                food_fiber_per_100=food_obj.fiber,
                food_price_per_100=food_obj.typical_price_inr,
                quantity=item.quantity,
                unit=item.unit,
                serving_size=food_obj.serving_size
            )
            cals = scaled["calories"]
            prot = scaled["protein"]
            carbs = scaled["carbs"]
            fat = scaled["fat"]
            fiber = scaled["fiber"]
            cost = scaled["cost"]
        else:
            cals = 120.0
            prot = 5.0
            carbs = 20.0
            fat = 2.0
            fiber = 1.5
            cost = 15.0
            
        new_entry = FoodLog(
            user_id=current_user.id,
            daily_log_id=daily_log.id,
            food_item_id=food_obj.id if food_obj else None,
            food_name=item.food_name,
            meal_type=req.meal_type,
            serving_quantity=item.quantity,
            serving_unit=item.unit,
            calories=cals,
            protein=prot,
            carbs=carbs,
            fat=fat,
            fiber=fiber,
            cost=cost,
            is_scanned=True,
            scanned_image_path=req.scanned_image_path
        )
        db.add(new_entry)
        added_items.append(new_entry)
        
    db.commit()
    sync_daily_totals(daily_log, db)
    
    return {
        "status": "success",
        "message": f"Successfully logged {len(added_items)} items to {req.meal_type}!",
        "daily_calories": daily_log.total_calories,
        "daily_protein": daily_log.total_protein
    }
