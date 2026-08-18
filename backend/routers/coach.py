from datetime import datetime
import json
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import User, UserProfile, AIChatMessage, DailyNutritionLog
from backend.schemas import AICoachChatRequest, AICoachChatResponse
from backend.routers.auth import get_current_user
from backend.routers.food import get_or_create_daily_log, sync_daily_totals
from backend.services.ai_service import ai_service

router = APIRouter(prefix="/api/coach", tags=["NutriFit AI Coach"])

@router.post("/chat", response_model=AICoachChatResponse)
def chat_with_coach(
    req: AICoachChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    profile = current_user.profile
    if not profile:
        raise HTTPException(status_code=400, detail="Please complete profile onboarding first.")
        
    daily_log = get_or_create_daily_log(current_user.id, db)
    sync_daily_totals(daily_log, db)
    
    # Save user message
    user_msg_record = AIChatMessage(
        user_id=current_user.id,
        session_id=req.session_id or "default",
        role="user",
        content=req.message
    )
    db.add(user_msg_record)
    
    # Recent history
    recent_msgs = db.query(AIChatMessage).filter(
        AIChatMessage.user_id == current_user.id,
        AIChatMessage.session_id == (req.session_id or "default")
    ).order_by(AIChatMessage.created_at.desc()).limit(6).all()
    
    history_list = [{"role": m.role, "content": m.content} for m in reversed(recent_msgs)]
    
    prof_dict = {
        "full_name": current_user.full_name,
        "fitness_goal": profile.fitness_goal,
        "target_calories": profile.target_calories,
        "target_protein_g": profile.target_protein_g,
        "target_carbs_g": profile.target_carbs_g,
        "target_fat_g": profile.target_fat_g,
        "budget_amount": profile.budget_amount,
        "currency": profile.currency,
        "currency_symbol": profile.currency_symbol,
        "diet_preference": profile.diet_preference,
        "workout_experience": profile.workout_experience
    }
    
    today_dict = {
        "total_calories": daily_log.total_calories,
        "total_protein": daily_log.total_protein,
        "total_carbs": daily_log.total_carbs,
        "total_fat": daily_log.total_fat,
        "budget_spent": daily_log.budget_spent,
        "water_logged_ml": daily_log.water_logged_ml,
        "workout_completed": daily_log.workout_completed
    }
    
    reply = ai_service.chat_with_coach(
        profile_data=prof_dict,
        today_summary=today_dict,
        user_message=req.message,
        chat_history=history_list
    )
    
    # Save assistant message
    bot_msg_record = AIChatMessage(
        user_id=current_user.id,
        session_id=req.session_id or "default",
        role="assistant",
        content=reply
    )
    db.add(bot_msg_record)
    db.commit()
    
    return {
        "reply": reply,
        "session_id": req.session_id or "default",
        "timestamp": datetime.utcnow()
    }

@router.get("/history")
def get_chat_history(
    session_id: str = "default",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    msgs = db.query(AIChatMessage).filter(
        AIChatMessage.user_id == current_user.id,
        AIChatMessage.session_id == session_id
    ).order_by(AIChatMessage.created_at.asc()).all()
    
    return [
        {
            "id": m.id,
            "role": m.role,
            "content": m.content,
            "timestamp": m.created_at.strftime("%I:%M %p")
        }
        for m in msgs
    ]

@router.get("/quick-prompts")
def get_quick_prompts():
    return [
        "Can I eat biryani today?",
        "I only have ₹100 left for food today",
        "I am short on protein today, what should I eat?",
        "What should I eat for dinner with my remaining calories?",
        "I missed my workout session today, what should I do?",
        "Give me a vegetarian high-protein snack under 200 calories"
    ]
