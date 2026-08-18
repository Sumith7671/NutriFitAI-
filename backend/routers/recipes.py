import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import Recipe
from backend.schemas import RecipeSchema

router = APIRouter(prefix="/api/recipes", tags=["Recipes System"])

@router.get("")
def list_recipes(
    category: Optional[str] = None,
    diet: Optional[str] = None,
    max_cals: Optional[float] = None,
    high_protein: bool = False,
    budget_friendly: bool = False,
    q: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(Recipe)
    
    if q:
        query = query.filter(Recipe.title.ilike(f"%{q}%"))
    if category and category.lower() != "all":
        query = query.filter(Recipe.meal_category.ilike(category))
    if diet:
        if diet.lower() == "vegan":
            query = query.filter(Recipe.is_vegan == True)
        elif diet.lower() == "vegetarian":
            query = query.filter(Recipe.is_vegetarian == True)
            
    if max_cals:
        query = query.filter(Recipe.calories <= max_cals)
        
    recipes = query.all()
    
    results = []
    for r in recipes:
        tags = json.loads(r.tags) if r.tags else []
        if high_protein and "High Protein" not in tags and r.protein < 25.0:
            continue
        if budget_friendly and "Budget" not in tags and r.estimated_cost_inr > 40.0:
            continue
            
        results.append({
            "id": r.id,
            "title": r.title,
            "description": r.description,
            "prep_time_mins": r.prep_time_mins,
            "cook_time_mins": r.cook_time_mins,
            "total_time_mins": r.prep_time_mins + r.cook_time_mins,
            "servings": r.servings,
            "meal_category": r.meal_category,
            "calories": r.calories,
            "protein": r.protein,
            "carbs": r.carbs,
            "fat": r.fat,
            "fiber": r.fiber,
            "estimated_cost_inr": r.estimated_cost_inr,
            "is_vegetarian": r.is_vegetarian,
            "is_vegan": r.is_vegan,
            "cuisine": r.cuisine,
            "tags": tags,
            "ingredients": json.loads(r.ingredients) if r.ingredients else [],
            "instructions": json.loads(r.instructions) if r.instructions else []
        })
        
    return results

@router.get("/{recipe_id}")
def get_recipe_detail(recipe_id: int, db: Session = Depends(get_db)):
    r = db.query(Recipe).filter(Recipe.id == recipe_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Recipe not found.")
        
    return {
        "id": r.id,
        "title": r.title,
        "description": r.description,
        "prep_time_mins": r.prep_time_mins,
        "cook_time_mins": r.cook_time_mins,
        "servings": r.servings,
        "meal_category": r.meal_category,
        "calories": r.calories,
        "protein": r.protein,
        "carbs": r.carbs,
        "fat": r.fat,
        "fiber": r.fiber,
        "estimated_cost_inr": r.estimated_cost_inr,
        "is_vegetarian": r.is_vegetarian,
        "is_vegan": r.is_vegan,
        "cuisine": r.cuisine,
        "tags": json.loads(r.tags) if r.tags else [],
        "ingredients": json.loads(r.ingredients) if r.ingredients else [],
        "instructions": json.loads(r.instructions) if r.instructions else []
    }
