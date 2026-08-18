import json
from datetime import date, datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import User, UserProfile, WorkoutPlan, WorkoutLog, Exercise, DailyNutritionLog
from backend.schemas import LogWorkoutSessionRequest
from backend.routers.auth import get_current_user
from backend.services.ai_service import ai_service

router = APIRouter(prefix="/api/workout", tags=["AI Workout Engine & Tracking"])

@router.get("/current")
def get_current_workout_plan(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    plan = db.query(WorkoutPlan).filter(
        WorkoutPlan.user_id == current_user.id,
        WorkoutPlan.is_active == True
    ).order_by(WorkoutPlan.created_at.desc()).first()
    
    if not plan:
        # Generate on demand
        profile = current_user.profile
        if not profile:
            raise HTTPException(status_code=400, detail="Please complete profile onboarding first.")
            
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
        prof_dict = {
            "fitness_goal": profile.fitness_goal,
            "workout_experience": profile.workout_experience,
            "workout_location": profile.workout_location,
            "workout_days_per_week": profile.workout_days_per_week,
            "workout_duration_mins": profile.workout_duration_mins,
            "injury_restrictions": profile.injury_restrictions
        }
        gen = ai_service.generate_workout_routine(prof_dict, ex_db_dicts)
        plan = WorkoutPlan(
            user_id=current_user.id,
            split_name=gen["split_name"],
            days_per_week=gen["days_per_week"],
            schedule_data=json.dumps(gen["schedule"]),
            safety_notes=json.dumps(gen.get("safety_warnings", [])),
            is_active=True
        )
        db.add(plan)
        db.commit()
        db.refresh(plan)

    return {
        "id": plan.id,
        "split_name": plan.split_name,
        "days_per_week": plan.days_per_week,
        "schedule": json.loads(plan.schedule_data),
        "safety_notes": json.loads(plan.safety_notes) if plan.safety_notes else [],
        "created_at": plan.created_at
    }

@router.post("/generate")
def generate_new_workout_plan(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    profile = current_user.profile
    if not profile:
        raise HTTPException(status_code=400, detail="Please complete profile onboarding first.")
        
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
    prof_dict = {
        "fitness_goal": profile.fitness_goal,
        "workout_experience": profile.workout_experience,
        "workout_location": profile.workout_location,
        "workout_days_per_week": profile.workout_days_per_week,
        "workout_duration_mins": profile.workout_duration_mins,
        "injury_restrictions": profile.injury_restrictions
    }
    gen = ai_service.generate_workout_routine(prof_dict, ex_db_dicts)
    
    # Deactivate older plans
    db.query(WorkoutPlan).filter(WorkoutPlan.user_id == current_user.id).update({"is_active": False})
    
    new_plan = WorkoutPlan(
        user_id=current_user.id,
        split_name=gen["split_name"],
        days_per_week=gen["days_per_week"],
        schedule_data=json.dumps(gen["schedule"]),
        safety_notes=json.dumps(gen.get("safety_warnings", [])),
        is_active=True
    )
    db.add(new_plan)
    db.commit()
    db.refresh(new_plan)
    
    return {
        "status": "success",
        "message": "AI Workout routine generated successfully with injury screenings!",
        "plan_id": new_plan.id,
        "split_name": new_plan.split_name,
        "schedule": gen["schedule"]
    }

@router.post("/log")
def log_workout_session(
    req: LogWorkoutSessionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    ex_data = [item.model_dump() for item in req.exercises]
    
    new_log = WorkoutLog(
        user_id=current_user.id,
        workout_plan_id=req.workout_plan_id,
        day_name=req.day_name,
        session_date=date.today(),
        exercises_data=json.dumps(ex_data),
        duration_mins=req.duration_mins,
        calories_burned=req.calories_burned,
        completed=True,
        notes=req.notes
    )
    db.add(new_log)
    
    # Mark daily nutrition log workout as completed
    daily_nutri = db.query(DailyNutritionLog).filter(
        DailyNutritionLog.user_id == current_user.id,
        DailyNutritionLog.log_date == date.today()
    ).first()
    if daily_nutri:
        daily_nutri.workout_completed = True
        
    db.commit()
    db.refresh(new_log)
    
    return {
        "status": "success",
        "message": f"Workout session '{req.day_name}' logged successfully! Great work! 🔥",
        "log_id": new_log.id,
        "calories_burned": new_log.calories_burned
    }

@router.get("/history")
def get_workout_history(
    current_user: User = Depends(get_current_user),
    limit: int = 20,
    db: Session = Depends(get_db)
):
    logs = db.query(WorkoutLog).filter(
        WorkoutLog.user_id == current_user.id
    ).order_by(WorkoutLog.session_date.desc(), WorkoutLog.logged_at.desc()).limit(limit).all()
    
    return [
        {
            "id": l.id,
            "day_name": l.day_name,
            "session_date": l.session_date.isoformat(),
            "duration_mins": l.duration_mins,
            "calories_burned": l.calories_burned,
            "exercises": json.loads(l.exercises_data) if l.exercises_data else [],
            "notes": l.notes
        }
        for l in logs
    ]
