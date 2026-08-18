import os
import json
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from backend.config import settings, BASE_DIR
from backend.database import engine, Base, SessionLocal
from backend.models import User, FoodItem, Exercise, Recipe
from backend.routers.auth import hash_password
from backend.services.seed_data import FOOD_ITEMS_SEED, EXERCISES_SEED, RECIPES_SEED

# Routers
from backend.routers.auth import router as auth_router
from backend.routers.profile import router as profile_router
from backend.routers.nutrition import router as nutrition_router
from backend.routers.food import router as food_router
from backend.routers.workout import router as workout_router
from backend.routers.progress import router as progress_router
from backend.routers.coach import router as coach_router
from backend.routers.recipes import router as recipes_router
from backend.routers.admin import router as admin_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("nutrifit.main")

def seed_database_if_empty():
    db = SessionLocal()
    try:
        # 1. Seed Foods
        if db.query(FoodItem).count() == 0:
            logger.info("Seeding 100+ food items into database...")
            for f in FOOD_ITEMS_SEED:
                item = FoodItem(
                    name=f["name"],
                    category=f["category"],
                    serving_size=f["serving_size"],
                    serving_unit=f["serving_unit"],
                    calories=f["calories"],
                    protein=f["protein"],
                    carbs=f["carbs"],
                    fat=f["fat"],
                    fiber=f.get("fiber", 0.0),
                    typical_price_inr=f.get("typical_price_inr", 20.0),
                    is_vegetarian=f.get("is_vegetarian", True),
                    is_vegan=f.get("is_vegan", False),
                    is_eggetarian=f.get("is_eggetarian", False),
                    cuisine=f.get("cuisine", "Indian"),
                    allergens=json.dumps(f.get("allergens", [])),
                    image_url=f.get("image_url", ""),
                    is_verified=True
                )
                db.add(item)
            db.commit()
            logger.info("Food items seeded successfully.")

        # 2. Seed Exercises
        if db.query(Exercise).count() == 0:
            logger.info("Seeding 30+ exercises into database...")
            for e in EXERCISES_SEED:
                ex = Exercise(
                    name=e["name"],
                    category=e["category"],
                    equipment_needed=e["equipment_needed"],
                    difficulty=e["difficulty"],
                    target_muscles=json.dumps(e["target_muscles"]),
                    instructions=json.dumps(e["instructions"]),
                    injury_flags=json.dumps(e.get("injury_flags", [])),
                    alternative_exercise_names=json.dumps(e.get("alternative_exercise_names", [])),
                    calories_burned_per_min=e.get("calories_burned_per_min", 6.0)
                )
                db.add(ex)
            db.commit()
            logger.info("Exercises seeded successfully.")

        # 3. Seed Recipes
        if db.query(Recipe).count() == 0:
            logger.info("Seeding 20+ recipes into database...")
            for r in RECIPES_SEED:
                rec = Recipe(
                    title=r["title"],
                    description=r.get("description", ""),
                    prep_time_mins=r["prep_time_mins"],
                    cook_time_mins=r["cook_time_mins"],
                    servings=r["servings"],
                    meal_category=r["meal_category"],
                    is_vegetarian=r["is_vegetarian"],
                    is_vegan=r["is_vegan"],
                    cuisine=r["cuisine"],
                    tags=json.dumps(r.get("tags", [])),
                    calories=r["calories"],
                    protein=r["protein"],
                    carbs=r["carbs"],
                    fat=r["fat"],
                    fiber=r.get("fiber", 0.0),
                    estimated_cost_inr=r.get("estimated_cost_inr", 40.0),
                    ingredients=json.dumps(r["ingredients"]),
                    instructions=json.dumps(r["instructions"])
                )
                db.add(rec)
            db.commit()
            logger.info("Recipes seeded successfully.")

        # 4. Seed Demo and Admin users
        if db.query(User).count() == 0:
            logger.info("Creating default demo & admin accounts...")
            demo_user = User(
                email="demo@nutrifit.ai",
                hashed_password=hash_password("password123"),
                full_name="Alex Sharma",
                role="user",
                is_active=True
            )
            admin_user = User(
                email="admin@nutrifit.ai",
                hashed_password=hash_password("admin123"),
                full_name="Dr. Priya Rao (Admin)",
                role="admin",
                is_active=True
            )
            db.add(demo_user)
            db.add(admin_user)
            db.commit()
            logger.info("Demo & Admin users created successfully.")
    except Exception as e:
        logger.error(f"Error seeding database: {e}")
        db.rollback()
    finally:
        db.close()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Create tables & seed data
    Base.metadata.create_all(bind=engine)
    seed_database_if_empty()
    yield
    # Shutdown

app = FastAPI(
    title="NutriFit AI - Production Platform API",
    description="Deterministic Nutrition Engine, AI Vision Scanner, Budget Optimization & Adaptive Workout Planning API",
    version="1.0.0",
    lifespan=lifespan
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount API Routers
app.include_router(auth_router)
app.include_router(profile_router)
app.include_router(nutrition_router)
app.include_router(food_router)
app.include_router(workout_router)
app.include_router(progress_router)
app.include_router(coach_router)
app.include_router(recipes_router)
app.include_router(admin_router)

# Mount Static Assets & Uploads
uploads_path = str(BASE_DIR / "uploads")
frontend_path = str(BASE_DIR / "frontend")
css_path = os.path.join(frontend_path, "css")
js_path = os.path.join(frontend_path, "js")

os.makedirs(uploads_path, exist_ok=True)
os.makedirs(frontend_path, exist_ok=True)
os.makedirs(css_path, exist_ok=True)
os.makedirs(js_path, exist_ok=True)

app.mount("/uploads", StaticFiles(directory=uploads_path), name="uploads")
app.mount("/css", StaticFiles(directory=css_path), name="css")
app.mount("/js", StaticFiles(directory=js_path), name="js")

@app.get("/health")
def health_check():
    return {"status": "ok", "service": "NutriFit AI", "version": "1.0.0"}

# Catch-all route to serve SPA frontend
@app.get("/{full_path:path}")
async def serve_spa(full_path: str):
    index_file = os.path.join(frontend_path, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file)
    return {"message": "NutriFit AI backend running. Frontend index.html not yet placed."}
