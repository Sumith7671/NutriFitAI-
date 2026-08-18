from datetime import datetime, date
import json
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, Text, Date, DateTime, ForeignKey, Enum as SQLEnum
)
from sqlalchemy.orm import relationship
from backend.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=False)
    role = Column(String(20), default="user")  # 'user' or 'admin'
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    profile = relationship("UserProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    nutrition_plans = relationship("NutritionPlan", back_populates="user", cascade="all, delete-orphan")
    daily_nutrition_logs = relationship("DailyNutritionLog", back_populates="user", cascade="all, delete-orphan")
    food_logs = relationship("FoodLog", back_populates="user", cascade="all, delete-orphan")
    workout_plans = relationship("WorkoutPlan", back_populates="user", cascade="all, delete-orphan")
    workout_logs = relationship("WorkoutLog", back_populates="user", cascade="all, delete-orphan")
    progress_logs = relationship("ProgressLog", back_populates="user", cascade="all, delete-orphan")
    chat_messages = relationship("AIChatMessage", back_populates="user", cascade="all, delete-orphan")
    achievements = relationship("Achievement", back_populates="user", cascade="all, delete-orphan")


class UserProfile(Base):
    __tablename__ = "user_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    
    # Step 1: Basic Info
    age = Column(Integer, nullable=False, default=25)
    gender = Column(String(20), nullable=False, default="male")  # male, female, other
    height_cm = Column(Float, nullable=False, default=175.0)
    weight_kg = Column(Float, nullable=False, default=70.0)
    target_weight_kg = Column(Float, nullable=True, default=65.0)
    timeline_weeks = Column(Integer, nullable=True, default=12)
    
    # Step 2: Goal
    fitness_goal = Column(String(50), nullable=False, default="Weight Loss")
    # Options: Weight Loss, Fat Loss, Weight Gain, Muscle Gain, Body Recomposition, Maintenance, General Fitness
    
    # Step 3: Activity Level
    activity_level = Column(String(50), nullable=False, default="Moderately Active")
    # Options: Sedentary, Lightly Active, Moderately Active, Very Active, Extremely Active
    daily_steps_target = Column(Integer, default=8000)
    exercise_frequency_days = Column(Integer, default=4)
    
    # Step 4: Diet Preference
    diet_preference = Column(String(50), nullable=False, default="Vegetarian")
    # Vegetarian, Non-Vegetarian, Vegan, Eggetarian
    cuisine_preference = Column(String(50), default="Indian") # Indian, Western, Mixed, Custom
    
    # Step 5: Food Preferences & Allergies
    allergies = Column(Text, default="[]")  # JSON array of strings
    food_dislikes = Column(Text, default="[]")  # JSON array
    food_likes = Column(Text, default="[]")  # JSON array
    religious_restrictions = Column(String(100), default="None")
    spicy_preference = Column(String(50), default="Medium")  # Mild, Medium, High
    dairy_preference = Column(String(50), default="Regular")  # Regular, Lactose-free, None
    
    # Step 6: Budget
    budget_amount = Column(Float, default=250.0)
    budget_period = Column(String(20), default="daily")  # daily, weekly, monthly
    currency = Column(String(10), default="INR")
    currency_symbol = Column(String(5), default="₹")
    
    # Step 7: Meal Preferences
    meals_per_day = Column(Integer, default=4)  # 2 to 6
    meal_preferences = Column(Text, default="{}")  # JSON dict
    
    # Step 8: Workout Info
    workout_experience = Column(String(30), default="Beginner")  # Beginner, Intermediate, Advanced
    workout_location = Column(String(30), default="Gym")  # Gym, Home, Outdoor
    available_equipment = Column(Text, default="[]")  # JSON array: Dumbbells, Barbell, Resistance Bands, etc.
    workout_days_per_week = Column(Integer, default=4)
    workout_duration_mins = Column(Integer, default=45)
    preferred_workout_style = Column(String(50), default="Hypertrophy")  # Strength, Hypertrophy, HIIT, Cardio, Calisthenics
    injury_restrictions = Column(Text, default="[]")  # JSON array: Lower Back, Knee, Shoulder, etc.
    
    # Computed Nutrition Targets
    bmr = Column(Float, default=1650.0)
    tdee = Column(Float, default=2300.0)
    target_calories = Column(Float, default=1850.0)
    target_protein_g = Column(Float, default=140.0)
    target_carbs_g = Column(Float, default=180.0)
    target_fat_g = Column(Float, default=60.0)
    target_fiber_g = Column(Float, default=30.0)
    target_water_ml = Column(Float, default=3000.0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="profile")


class FoodItem(Base):
    __tablename__ = "food_items"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False, index=True)
    category = Column(String(50), index=True)  # Protein, Grains, Vegetables, Dairy, Fruits, Legumes, Fats, Snacks
    serving_size = Column(Float, default=100.0)
    serving_unit = Column(String(30), default="g")  # g, ml, piece, cup, tbsp
    calories = Column(Float, nullable=False)
    protein = Column(Float, default=0.0)
    carbs = Column(Float, default=0.0)
    fat = Column(Float, default=0.0)
    fiber = Column(Float, default=0.0)
    typical_price_inr = Column(Float, default=20.0)  # Price per serving size in INR
    is_vegetarian = Column(Boolean, default=True)
    is_vegan = Column(Boolean, default=False)
    is_eggetarian = Column(Boolean, default=False)
    cuisine = Column(String(50), default="Indian")
    allergens = Column(Text, default="[]")  # JSON array: ["dairy", "gluten", "nuts", etc.]
    image_url = Column(String(255), nullable=True)
    is_verified = Column(Boolean, default=True)


class Recipe(Base):
    __tablename__ = "recipes"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    prep_time_mins = Column(Integer, default=15)
    cook_time_mins = Column(Integer, default=20)
    servings = Column(Integer, default=1)
    ingredients = Column(Text, nullable=False)  # JSON array of {name, quantity, unit, calories, protein, carbs, fat, cost}
    instructions = Column(Text, nullable=False)  # JSON array of step strings
    calories = Column(Float, default=0.0)
    protein = Column(Float, default=0.0)
    carbs = Column(Float, default=0.0)
    fat = Column(Float, default=0.0)
    fiber = Column(Float, default=0.0)
    estimated_cost_inr = Column(Float, default=50.0)
    meal_category = Column(String(50), default="Lunch")  # Breakfast, Lunch, Dinner, Snack
    is_vegetarian = Column(Boolean, default=True)
    is_vegan = Column(Boolean, default=False)
    cuisine = Column(String(50), default="Indian")
    tags = Column(Text, default="[]")  # JSON array: ["High Protein", "Budget", "Quick", "Low Calorie"]
    image_url = Column(String(255), nullable=True)


class Exercise(Base):
    __tablename__ = "exercises"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False, index=True)
    category = Column(String(50), index=True)  # Chest, Back, Shoulders, Legs, Arms, Core, Cardio
    equipment_needed = Column(String(100), default="Bodyweight")  # Barbell, Dumbbell, Machine, Cable, Bodyweight, Bands
    difficulty = Column(String(30), default="Beginner")  # Beginner, Intermediate, Advanced
    target_muscles = Column(Text, default="[]")  # JSON array
    instructions = Column(Text, default="[]")  # JSON array of steps
    injury_flags = Column(Text, default="[]")  # JSON array: ["Lower Back", "Shoulder", "Knee", "Wrist"]
    alternative_exercise_names = Column(Text, default="[]")  # JSON array of safer alternative names
    calories_burned_per_min = Column(Float, default=6.0)


class NutritionPlan(Base):
    __tablename__ = "nutrition_plans"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    daily_calories = Column(Float, nullable=False)
    protein_g = Column(Float, nullable=False)
    carbs_g = Column(Float, nullable=False)
    fat_g = Column(Float, nullable=False)
    fiber_g = Column(Float, nullable=False)
    water_ml = Column(Float, default=3000.0)
    estimated_daily_cost = Column(Float, default=0.0)
    currency = Column(String(10), default="INR")
    plan_data = Column(Text, nullable=False)  # JSON structure containing 7 days of meals (Breakfast, Lunch, Dinner, Snack)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="nutrition_plans")


class DailyNutritionLog(Base):
    __tablename__ = "daily_nutrition_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    log_date = Column(Date, default=date.today, index=True)
    total_calories = Column(Float, default=0.0)
    total_protein = Column(Float, default=0.0)
    total_carbs = Column(Float, default=0.0)
    total_fat = Column(Float, default=0.0)
    total_fiber = Column(Float, default=0.0)
    water_logged_ml = Column(Float, default=0.0)
    budget_spent = Column(Float, default=0.0)
    steps_logged = Column(Integer, default=0)
    workout_completed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="daily_nutrition_logs")
    food_logs = relationship("FoodLog", back_populates="daily_log", cascade="all, delete-orphan")


class FoodLog(Base):
    __tablename__ = "food_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    daily_log_id = Column(Integer, ForeignKey("daily_nutrition_logs.id", ondelete="CASCADE"), nullable=True)
    food_item_id = Column(Integer, ForeignKey("food_items.id", ondelete="SET NULL"), nullable=True)
    food_name = Column(String(150), nullable=False)
    meal_type = Column(String(30), default="Breakfast")  # Breakfast, Lunch, Dinner, Snack
    serving_quantity = Column(Float, default=1.0)
    serving_unit = Column(String(30), default="serving")
    calories = Column(Float, nullable=False)
    protein = Column(Float, default=0.0)
    carbs = Column(Float, default=0.0)
    fat = Column(Float, default=0.0)
    fiber = Column(Float, default=0.0)
    cost = Column(Float, default=0.0)
    is_scanned = Column(Boolean, default=False)
    scanned_image_path = Column(String(255), nullable=True)
    logged_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="food_logs")
    daily_log = relationship("DailyNutritionLog", back_populates="food_logs")


class WorkoutPlan(Base):
    __tablename__ = "workout_plans"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    split_name = Column(String(100), default="Push Pull Legs")
    days_per_week = Column(Integer, default=4)
    schedule_data = Column(Text, nullable=False)  # JSON structure of daily workouts with exercises, sets, reps, rest
    safety_notes = Column(Text, default="[]")  # JSON array of cautions & modifications
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="workout_plans")


class WorkoutLog(Base):
    __tablename__ = "workout_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workout_plan_id = Column(Integer, ForeignKey("workout_plans.id", ondelete="SET NULL"), nullable=True)
    day_name = Column(String(100), default="Chest & Triceps")
    session_date = Column(Date, default=date.today)
    exercises_data = Column(Text, default="[]")  # JSON array of [{exercise_name, sets: [{set_num, weight_kg, reps, completed}]}]
    duration_mins = Column(Integer, default=45)
    calories_burned = Column(Float, default=250.0)
    completed = Column(Boolean, default=True)
    notes = Column(Text, nullable=True)
    logged_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="workout_logs")


class ProgressLog(Base):
    __tablename__ = "progress_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    log_date = Column(Date, default=date.today, index=True)
    weight_kg = Column(Float, nullable=True)
    waist_cm = Column(Float, nullable=True)
    body_fat_pct = Column(Float, nullable=True)
    steps_count = Column(Integer, default=0)
    calories_consumed = Column(Float, default=0.0)
    protein_consumed = Column(Float, default=0.0)
    workout_done = Column(Boolean, default=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="progress_logs")


class AIChatMessage(Base):
    __tablename__ = "ai_chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    session_id = Column(String(100), index=True, default="default")
    role = Column(String(20), nullable=False)  # 'user', 'assistant', 'system'
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="chat_messages")


class Achievement(Base):
    __tablename__ = "achievements"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    badge_key = Column(String(50), nullable=False)
    badge_title = Column(String(100), nullable=False)
    badge_icon = Column(String(30), default="trophy")
    description = Column(String(255), nullable=False)
    unlocked_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="achievements")
