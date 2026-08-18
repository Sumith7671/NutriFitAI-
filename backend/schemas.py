from datetime import datetime, date
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, EmailStr, Field

# --- AUTH SCHEMAS ---
class UserRegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6)
    full_name: str = Field(..., min_length=2)

class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int
    email: str
    full_name: str
    role: str
    has_profile: bool

class UserResponse(BaseModel):
    id: int
    email: str
    full_name: str
    role: str
    is_active: bool
    created_at: datetime
    has_profile: bool = False

    class Config:
        from_attributes = True

# --- ONBOARDING & PROFILE SCHEMAS ---
class OnboardingStepData(BaseModel):
    # Step 1: Basic Info
    full_name: Optional[str] = "Athlete"
    age: int = Field(default=25, ge=12, le=100)
    gender: str = "male"  # male, female, other
    height_value: float = Field(default=175.0, ge=50, le=250)
    height_unit: str = "cm"  # cm, ft
    height_inches: float = 0.0
    weight_value: float = Field(default=70.0, ge=30, le=300)
    weight_unit: str = "kg"  # kg, lb
    target_weight_kg: Optional[float] = 65.0
    timeline_weeks: Optional[int] = 12

    # Step 2: Goal
    fitness_goal: str = "Weight Loss"

    # Step 3: Activity Level
    activity_level: str = "Moderately Active"
    daily_steps_target: int = 8000
    exercise_frequency_days: int = 4

    # Step 4: Diet Preference
    diet_preference: str = "Vegetarian"
    cuisine_preference: str = "Indian"

    # Step 5: Food Preferences & Allergies
    allergies: List[str] = []
    food_dislikes: List[str] = []
    food_likes: List[str] = []
    religious_restrictions: str = "None"
    spicy_preference: str = "Medium"
    dairy_preference: str = "Regular"

    # Step 6: Budget
    budget_amount: float = Field(default=250.0, ge=10)
    budget_period: str = "daily"  # daily, weekly, monthly
    currency: str = "INR"

    # Step 7: Meal Preferences
    meals_per_day: int = Field(default=4, ge=2, le=6)

    # Step 8: Workout Info
    workout_experience: str = "Beginner"
    workout_location: str = "Gym"
    available_equipment: List[str] = ["Dumbbells", "Barbell"]
    workout_days_per_week: int = Field(default=4, ge=1, le=7)
    workout_duration_mins: int = Field(default=45, ge=15, le=120)
    preferred_workout_style: str = "Hypertrophy"
    injury_restrictions: List[str] = []

class UserProfileResponse(BaseModel):
    id: int
    user_id: int
    age: int
    gender: str
    height_cm: float
    weight_kg: float
    target_weight_kg: Optional[float]
    timeline_weeks: Optional[int]
    fitness_goal: str
    activity_level: str
    daily_steps_target: int
    exercise_frequency_days: int
    diet_preference: str
    cuisine_preference: str
    allergies: List[str]
    food_dislikes: List[str]
    food_likes: List[str]
    budget_amount: float
    budget_period: str
    currency: str
    currency_symbol: str
    meals_per_day: int
    workout_experience: str
    workout_location: str
    available_equipment: List[str]
    workout_days_per_week: int
    workout_duration_mins: int
    preferred_workout_style: str
    injury_restrictions: List[str]
    bmr: float
    tdee: float
    target_calories: float
    target_protein_g: float
    target_carbs_g: float
    target_fat_g: float
    target_fiber_g: float
    target_water_ml: float

    class Config:
        from_attributes = True

# --- NUTRITION & MEAL SCHEMAS ---
class FoodItemSchema(BaseModel):
    id: int
    name: str
    category: str
    serving_size: float
    serving_unit: str
    calories: float
    protein: float
    carbs: float
    fat: float
    fiber: float
    typical_price_inr: float
    is_vegetarian: bool
    is_vegan: bool
    is_eggetarian: bool
    cuisine: str
    allergens: List[str]
    image_url: Optional[str]

    class Config:
        from_attributes = True

class RegenerateMealRequest(BaseModel):
    meal_type: str  # Breakfast, Lunch, Dinner, Snack
    target_calories: Optional[float] = None
    target_protein: Optional[float] = None

class SubstituteFoodRequest(BaseModel):
    food_name: str
    quantity: float
    unit: str = "g"

# --- FOOD LOGGING & SCANNER SCHEMAS ---
class LogFoodItemRequest(BaseModel):
    food_item_id: Optional[int] = None
    food_name: str
    meal_type: str = "Breakfast"
    serving_quantity: float = 1.0
    serving_unit: str = "serving"
    calories: Optional[float] = None
    protein: Optional[float] = None
    carbs: Optional[float] = None
    fat: Optional[float] = None
    fiber: Optional[float] = None
    cost: Optional[float] = None
    is_scanned: bool = False
    scanned_image_path: Optional[str] = None

class LogWaterRequest(BaseModel):
    amount_ml: float = 250.0

class ConfirmScannedFoodItem(BaseModel):
    food_id: Optional[int] = None
    food_name: str
    quantity: float
    unit: str
    meal_type: str = "Lunch"

class ConfirmScanRequest(BaseModel):
    items: List[ConfirmScannedFoodItem]
    meal_type: str = "Lunch"
    scanned_image_path: Optional[str] = None

# --- WORKOUT SCHEMAS ---
class SetLog(BaseModel):
    set_num: int
    weight_kg: float
    reps: int
    completed: bool = True

class ExerciseLogItem(BaseModel):
    exercise_name: str
    category: Optional[str] = "General"
    sets: List[SetLog]

class LogWorkoutSessionRequest(BaseModel):
    day_name: str = "Chest & Triceps"
    workout_plan_id: Optional[int] = None
    exercises: List[ExerciseLogItem]
    duration_mins: int = 45
    calories_burned: float = 250.0
    notes: Optional[str] = None

# --- PROGRESS SCHEMAS ---
class LogProgressRequest(BaseModel):
    weight_kg: Optional[float] = None
    waist_cm: Optional[float] = None
    body_fat_pct: Optional[float] = None
    steps_count: Optional[int] = None
    notes: Optional[str] = None

# --- AI COACH SCHEMAS ---
class AICoachChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = "default"

class AICoachChatResponse(BaseModel):
    reply: str
    session_id: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)

# --- RECIPE SCHEMAS ---
class RecipeSchema(BaseModel):
    id: int
    title: str
    description: Optional[str]
    prep_time_mins: int
    cook_time_mins: int
    servings: int
    meal_category: str
    calories: float
    protein: float
    carbs: float
    fat: float
    fiber: float
    estimated_cost_inr: float
    is_vegetarian: bool
    is_vegan: bool
    cuisine: str
    tags: List[str]
    ingredients: List[Dict[str, Any]]
    instructions: List[str]

    class Config:
        from_attributes = True
