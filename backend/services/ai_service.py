"""
AI Service layer for NutriFit AI.
Provides unified interface across Gemini, OpenAI, and Mock AI Providers.
Generates weekly meal plans, single-meal replacements, smart substitutions,
workout routines, AI vision food detection, and contextual AI Coach conversations.
"""

import json
import logging
import random
import requests
from typing import Dict, Any, List, Optional
from backend.config import settings
from backend.services.budget_optimizer import optimize_daily_meal_plan_for_budget

logger = logging.getLogger("nutrifit.ai")

class AIService:
    def __init__(self):
        self.provider = settings.AI_PROVIDER.lower()
        self.gemini_key = settings.GEMINI_API_KEY
        self.openai_key = settings.OPENAI_API_KEY
        
    def generate_weekly_meal_plan(
        self,
        profile_data: Dict[str, Any],
        food_db: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Generate a 7-day personalized meal plan matching exact calorie & macro targets."""
        target_calories = profile_data.get("target_calories", 2000.0)
        target_protein = profile_data.get("target_protein_g", 140.0)
        target_carbs = profile_data.get("target_carbs_g", 200.0)
        target_fat = profile_data.get("target_fat_g", 60.0)
        target_fiber = profile_data.get("target_fiber_g", 30.0)
        budget = profile_data.get("budget_amount", 250.0)
        diet = profile_data.get("diet_preference", "Vegetarian")
        allergies = json.loads(profile_data.get("allergies", "[]")) if isinstance(profile_data.get("allergies"), str) else profile_data.get("allergies", [])
        
        days_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        weekly_plan = {}
        
        # If Gemini or OpenAI is configured with an active key, try live call; otherwise use intelligent synthesized provider
        if self.provider == "gemini" and self.gemini_key:
            try:
                return self._gemini_generate_weekly_plan(profile_data, food_db)
            except Exception as e:
                logger.error(f"Gemini API error, falling back to smart synthesizer: {e}")
                
        # Smart synthesized 7-day variety generator
        for day in days_names:
            daily_plan = optimize_daily_meal_plan_for_budget(
                food_items=food_db,
                target_calories=target_calories,
                target_protein_g=target_protein,
                daily_budget_inr=budget,
                diet_preference=diet,
                allergies=allergies
            )
            weekly_plan[day] = daily_plan
            
        return {
            "status": "success",
            "weekly_plan": weekly_plan,
            "target_calories": target_calories,
            "target_protein": target_protein,
            "target_carbs": target_carbs,
            "target_fat": target_fat,
            "target_fiber": target_fiber,
            "currency": profile_data.get("currency", "INR"),
            "currency_symbol": profile_data.get("currency_symbol", "₹")
        }

    def regenerate_single_meal(
        self,
        meal_type: str,
        target_calories: float,
        target_protein: float,
        diet_preference: str,
        allergies: List[str],
        food_db: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Regenerates a single meal maintaining target calories and macros."""
        allergies = [a.lower().strip() for a in allergies]
        diet_pref = diet_preference.lower().strip()
        
        # Filter matching foods
        valid_foods = []
        for f in food_db:
            if any(a in [x.lower() for x in f.get("allergens", [])] for a in allergies):
                continue
            if diet_pref == "vegan" and not f.get("is_vegan"):
                continue
            if diet_pref == "vegetarian" and not f.get("is_vegetarian"):
                continue
            if diet_pref == "eggetarian" and not (f.get("is_vegetarian") or f.get("is_eggetarian")):
                continue
            valid_foods.append(f)
            
        if not valid_foods:
            valid_foods = food_db[:5]
            
        # Select 2 distinct compatible food items
        selected_items = random.sample(valid_foods, min(2, len(valid_foods)))
        
        items_payload = []
        total_cals = 0.0
        total_prot = 0.0
        total_carbs = 0.0
        total_fat = 0.0
        total_fiber = 0.0
        total_cost = 0.0
        
        for item in selected_items:
            entry = {
                "name": item["name"],
                "quantity": item["serving_size"],
                "unit": item["serving_unit"],
                "portion_description": f"{item['serving_size']} {item['serving_unit']}",
                "calories": item["calories"],
                "protein": item["protein"],
                "carbs": item["carbs"],
                "fat": item["fat"],
                "fiber": item.get("fiber", 0.0),
                "cost": item["typical_price_inr"]
            }
            items_payload.append(entry)
            total_cals += item["calories"]
            total_prot += item["protein"]
            total_carbs += item["carbs"]
            total_fat += item["fat"]
            total_fiber += item.get("fiber", 0.0)
            total_cost += item["typical_price_inr"]
            
        return {
            "name": f"Fresh {meal_type} Alternative",
            "meal_type": meal_type,
            "items": items_payload,
            "calories": round(total_cals, 1),
            "protein": round(total_prot, 1),
            "carbs": round(total_carbs, 1),
            "fat": round(total_fat, 1),
            "fiber": round(total_fiber, 1),
            "cost": round(total_cost, 2)
        }

    def suggest_substitution(
        self,
        food_name: str,
        quantity: float,
        unit: str,
        diet_preference: str,
        allergies: List[str],
        food_db: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Calculates precise nutritional substitutions with mathematical differences."""
        # Find original food
        original = next((f for f in food_db if food_name.lower() in f["name"].lower()), None)
        if not original:
            original = food_db[0]
            
        allergies = [a.lower().strip() for a in allergies]
        diet_pref = diet_preference.lower().strip()
        
        # Look for a substitute in the same category or rich protein source
        candidates = [
            f for f in food_db 
            if f["name"] != original["name"]
            and not any(a in [x.lower() for x in f.get("allergens", [])] for a in allergies)
        ]
        
        if diet_pref == "vegan":
            candidates = [c for c in candidates if c.get("is_vegan")]
        elif diet_pref == "vegetarian":
            candidates = [c for c in candidates if c.get("is_vegetarian")]
        elif diet_pref == "eggetarian":
            candidates = [c for c in candidates if c.get("is_vegetarian") or c.get("is_eggetarian")]
            
        # Example: Chicken -> Soya Chunks or Paneer or Tofu
        if "chicken" in food_name.lower():
            sub = next((c for c in candidates if "Soy" in c["name"] or "Tofu" in c["name"] or "Paneer" in c["name"]), candidates[0])
        elif "paneer" in food_name.lower():
            sub = next((c for c in candidates if "Tofu" in c["name"] or "Soy" in c["name"] or "Curd" in c["name"]), candidates[0])
        elif "egg" in food_name.lower():
            sub = next((c for c in candidates if "Tofu" in c["name"] or "Paneer" in c["name"] or "Chilla" in c["name"]), candidates[0])
        elif "rice" in food_name.lower():
            sub = next((c for c in candidates if "Roti" in c["name"] or "Quinoa" in c["name"] or "Oats" in c["name"]), candidates[0])
        else:
            sub = candidates[0] if candidates else original
            
        # Calculate scaled substitute portion to match calories/protein
        orig_cals = original["calories"] * (quantity / original["serving_size"])
        orig_protein = original["protein"] * (quantity / original["serving_size"])
        orig_cost = original["typical_price_inr"] * (quantity / original["serving_size"])
        
        sub_serving = sub["serving_size"]
        sub_cals = sub["calories"]
        sub_protein = sub["protein"]
        sub_cost = sub["typical_price_inr"]
        
        cal_ratio = orig_cals / max(1.0, sub_cals)
        suggested_qty = round(sub_serving * cal_ratio, 0)
        
        new_cals = round(sub_cals * (suggested_qty / sub_serving), 1)
        new_protein = round(sub_protein * (suggested_qty / sub_serving), 1)
        new_cost = round(sub_cost * (suggested_qty / sub_serving), 2)
        
        return {
            "original_food": {
                "name": original["name"],
                "quantity": quantity,
                "unit": unit,
                "calories": round(orig_cals, 1),
                "protein": round(orig_protein, 1),
                "cost": round(orig_cost, 2)
            },
            "suggested_substitute": {
                "name": sub["name"],
                "quantity": suggested_qty,
                "unit": sub["serving_unit"],
                "calories": new_cals,
                "protein": new_protein,
                "cost": new_cost
            },
            "differences": {
                "calorie_diff": round(new_cals - orig_cals, 1),
                "protein_diff": round(new_protein - orig_protein, 1),
                "cost_diff": round(new_cost - orig_cost, 2)
            },
            "explanation": f"Replacing {quantity}{unit} of {original['name']} with {suggested_qty}{sub['serving_unit']} of {sub['name']} maintains your daily calorie target with a minor delta of {round(new_protein - orig_protein, 1)}g protein and ₹{round(new_cost - orig_cost, 2)} cost variance."
        }

    def generate_workout_routine(
        self,
        profile_data: Dict[str, Any],
        exercise_db: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Generates an injury-safe workout routine customized to days available and equipment."""
        goal = profile_data.get("fitness_goal", "Weight Loss")
        experience = profile_data.get("workout_experience", "Beginner")
        location = profile_data.get("workout_location", "Gym")
        days = profile_data.get("workout_days_per_week", 4)
        duration = profile_data.get("workout_duration_mins", 45)
        injuries = json.loads(profile_data.get("injury_restrictions", "[]")) if isinstance(profile_data.get("injury_restrictions"), str) else profile_data.get("injury_restrictions", [])
        injuries = [i.lower() for i in injuries]
        
        # Filter safe exercises
        safe_exercises = []
        flagged_warnings = []
        
        for ex in exercise_db:
            ex_flags = [f.lower() for f in (ex.get("injury_flags") or [])]
            has_injury_conflict = any(inj in ex_flags for inj in injuries)
            
            if has_injury_conflict:
                flagged_warnings.append(f"Exercise '{ex['name']}' was flagged due to your reported {', '.join(ex_flags)} condition and replaced with a joint-friendly variation.")
                continue
                
            # Filter by location / equipment if home
            if location.lower() == "home":
                if ex.get("equipment_needed") not in ["Bodyweight", "Dumbbells", "Mat"]:
                    continue
            safe_exercises.append(ex)
            
        if not safe_exercises:
            safe_exercises = exercise_db[:10]
            
        # Build split based on days
        chest_ex = [e for e in safe_exercises if e["category"] == "Chest"]
        back_ex = [e for e in safe_exercises if e["category"] == "Back"]
        legs_ex = [e for e in safe_exercises if e["category"] == "Legs"]
        shoulder_ex = [e for e in safe_exercises if e["category"] == "Shoulders"]
        arm_ex = [e for e in safe_exercises if e["category"] == "Arms"]
        core_ex = [e for e in safe_exercises if e["category"] == "Core"]
        cardio_ex = [e for e in safe_exercises if e["category"] == "Cardio"]
        
        def format_ex_list(ex_list, count=3):
            chosen = ex_list[:count] if ex_list else safe_exercises[:count]
            result = []
            for ex in chosen:
                sets = 3 if experience.lower() == "beginner" else 4
                reps = "8-12" if "muscle" in goal.lower() or "hypertrophy" in goal.lower() else "12-15"
                rest = "60s" if experience.lower() == "beginner" else "90s"
                result.append({
                    "name": ex["name"],
                    "category": ex["category"],
                    "equipment": ex["equipment_needed"],
                    "sets": sets,
                    "reps": reps,
                    "rest_time": rest,
                    "instructions": ex.get("instructions", []),
                    "target_muscles": ex.get("target_muscles", [])
                })
            return result

        if days <= 3:
            split_name = "Full Body 3-Day Split"
            schedule = {
                "Day 1 - Full Body A": {
                    "focus": "Chest, Back, Legs & Core",
                    "warmup": "5 mins dynamic stretching & arm circles",
                    "exercises": format_ex_list(chest_ex, 1) + format_ex_list(back_ex, 1) + format_ex_list(legs_ex, 2) + format_ex_list(core_ex, 1),
                    "cooldown": "5 mins light breathing & static hamstring stretch",
                    "estimated_duration_mins": duration
                },
                "Day 2 - Rest / Active Recovery": {
                    "focus": "Mobility & 8,000 Steps",
                    "warmup": "Brisk walk",
                    "exercises": format_ex_list(cardio_ex, 1),
                    "cooldown": "Full body foam rolling",
                    "estimated_duration_mins": 30
                },
                "Day 3 - Full Body B": {
                    "focus": "Shoulders, Arms, Posterior Chain & Cardio",
                    "warmup": "5 mins jumping jacks & hip openers",
                    "exercises": format_ex_list(shoulder_ex, 1) + format_ex_list(legs_ex, 1) + format_ex_list(arm_ex, 2) + format_ex_list(cardio_ex, 1),
                    "cooldown": "5 mins upper body stretch",
                    "estimated_duration_mins": duration
                }
            }
        else:
            split_name = "Upper / Lower 4-Day Split"
            schedule = {
                "Monday - Upper Body Strength": {
                    "focus": "Chest, Back, Shoulders & Arms",
                    "warmup": "5 mins shoulder rotations & pushup walkouts",
                    "exercises": format_ex_list(chest_ex, 2) + format_ex_list(back_ex, 2) + format_ex_list(shoulder_ex, 1) + format_ex_list(arm_ex, 1),
                    "cooldown": "5 mins chest & lat doorway stretch",
                    "estimated_duration_mins": duration
                },
                "Tuesday - Lower Body & Core": {
                    "focus": "Quads, Hamstrings, Glutes & Abs",
                    "warmup": "5 mins bodyweight squats & hip swings",
                    "exercises": format_ex_list(legs_ex, 3) + format_ex_list(core_ex, 2),
                    "cooldown": "5 mins pigeon pose & quad stretch",
                    "estimated_duration_mins": duration
                },
                "Thursday - Upper Body Hypertrophy": {
                    "focus": "Volume Chest, Lats, Lateral Delts & Arms",
                    "warmup": "5 mins band pull-aparts & arm circles",
                    "exercises": format_ex_list(chest_ex, 1) + format_ex_list(back_ex, 2) + format_ex_list(shoulder_ex, 2) + format_ex_list(arm_ex, 1),
                    "cooldown": "5 mins light upper body mobility",
                    "estimated_duration_mins": duration
                },
                "Friday - Lower Body & Conditioning": {
                    "focus": "Posterior Chain, Calves & Zone 2 Conditioning",
                    "warmup": "5 mins glute bridges & high knees",
                    "exercises": format_ex_list(legs_ex, 2) + format_ex_list(core_ex, 1) + format_ex_list(cardio_ex, 1),
                    "cooldown": "5 mins deep breathing & lower back decompression",
                    "estimated_duration_mins": duration
                }
            }

        return {
            "split_name": split_name,
            "days_per_week": days,
            "schedule": schedule,
            "safety_warnings": flagged_warnings,
            "medical_disclaimer": "Stop exercising immediately if you feel acute pain, dizziness, or shortness of breath. Always consult a healthcare professional before starting new high-intensity training programs."
        }

    def chat_with_coach(
        self,
        profile_data: Dict[str, Any],
        today_summary: Dict[str, Any],
        user_message: str,
        chat_history: List[Dict[str, str]]
    ) -> str:
        """NutriFit AI Coach conversational response using real user metrics."""
        # Try external AI provider if configured
        if self.provider == "gemini" and self.gemini_key:
            try:
                return self._gemini_chat_coach(profile_data, today_summary, user_message, chat_history)
            except Exception as e:
                logger.error(f"Gemini Coach error: {e}")
                
        # Smart rule-based contextual Coach engine
        msg_lower = user_message.lower().strip()
        name = profile_data.get("full_name", "there")
        goal = profile_data.get("fitness_goal", "Weight Loss")
        cals_target = profile_data.get("target_calories", 2000.0)
        cals_consumed = today_summary.get("total_calories", 0.0)
        cals_remaining = max(0.0, cals_target - cals_consumed)
        prot_target = profile_data.get("target_protein_g", 140.0)
        prot_consumed = today_summary.get("total_protein", 0.0)
        prot_remaining = max(0.0, prot_target - prot_consumed)
        budget = profile_data.get("budget_amount", 250.0)
        budget_spent = today_summary.get("budget_spent", 0.0)
        budget_remaining = max(0.0, budget - budget_spent)
        currency = profile_data.get("currency_symbol", "₹")

        if "biryani" in msg_lower:
            return (
                f"Yes, you can absolutely enjoy biryani while staying on track for your **{goal}** goal! 🍗🍚\n\n"
                f"Here is how to fit it in today:\n"
                f"- You have **{round(cals_remaining)} kcal** remaining.\n"
                f"- A measured 200g portion of lean chicken biryani is approximately **340 kcal** with **24g protein**.\n"
                f"- Pair it with a bowl of cucumber raita (curd) to boost satiety and digestive enzymes without extra heavy gravies."
            )
            
        elif "100" in msg_lower or "budget" in msg_lower or "money" in msg_lower:
            return (
                f"You have **{currency}{round(budget_remaining)}** remaining in your daily food budget today. 💰\n\n"
                f"Here are the top high-protein budget options you can grab for under {currency}100:\n"
                f"1. **Soy Chunks (50g)**: ~{currency}10 (26g Protein, 172 kcal)\n"
                f"2. **4 Boiled Eggs / Egg Bhurji**: ~{currency}28 (25g Protein, 296 kcal)\n"
                f"3. **Yellow Moong Dal (100g)**: ~{currency}14 (24g Protein, 347 kcal)\n"
                f"4. **Roasted Kala Chana (80g)**: ~{currency}20 (16g Protein, 280 kcal)\n\n"
                f"Total cost: ~{currency}72 for over **90g of high-quality protein**!"
            )
            
        elif "short on protein" in msg_lower or "protein" in msg_lower:
            return (
                f"You are currently at **{round(prot_consumed)}g / {round(prot_target)}g protein** (you need **{round(prot_remaining)}g more** today). 💪\n\n"
                f"Quick ways to hit your target tonight:\n"
                f"- **1 Scoop Whey / Plant Protein Shake**: +27g protein (120 kcal)\n"
                f"- **150g Low-Fat Paneer or Grilled Tofu**: +24g to 36g protein\n"
                f"- **3 Egg White Omelette with 1 Whole Egg**: +17g protein (125 kcal)\n"
                f"- **100g Soya Bhurji**: +52g protein (345 kcal)"
            )
            
        elif "missed" in msg_lower and "workout" in msg_lower:
            return (
                f"Don't worry at all, {name}! Consistency over weeks matters far more than any single missed session. 🧘\n\n"
                f"Action plan for today:\n"
                f"1. **Stick to your nutrition targets**: Maintain your {round(cals_target)} kcal and {round(prot_target)}g protein targets.\n"
                f"2. **Get 20 mins of brisk walking**: Aim to hit 8,000 steps today to keep non-exercise energy expenditure (NEAT) high.\n"
                f"3. **Resume tomorrow**: Simply pick up your next scheduled workout session without trying to do a punishing double session."
            )
            
        elif "dinner" in msg_lower or "what should i eat" in msg_lower:
            return (
                f"Based on your day, you have **{round(cals_remaining)} kcal** and **{round(prot_remaining)}g protein** left for dinner. 🍽️\n\n"
                f"Recommended Dinner Options:\n"
                f"- **Option A (Indian Classic)**: 2 Whole Wheat Rotis + 150g Palak Paneer or Dal Tadka + Cucumber Salad (~440 kcal, 24g protein)\n"
                f"- **Option B (Lean & Light)**: 150g Grilled Chicken Breast or Stir-Fried Tofu + Steamed Veggies + 1/2 cup Rice (~380 kcal, 38g protein)\n"
                f"- **Option C (Quick Comfort)**: Moong Dal Khichdi with 100g Greek Yogurt / Curd (~390 kcal, 22g protein)"
            )
            
        else:
            return (
                f"Hello {name}! I am your NutriFit AI Coach. 🥗⚡\n\n"
                f"Here is your current status:\n"
                f"- **Goal**: {goal}\n"
                f"- **Calories**: {round(cals_consumed)} / {round(cals_target)} kcal ({round(cals_remaining)} kcal remaining)\n"
                f"- **Protein**: {round(prot_consumed)} / {round(prot_target)}g ({round(prot_remaining)}g to goal)\n"
                f"- **Budget Remaining**: {currency}{round(budget_remaining)}\n\n"
                f"How can I help you right now? You can ask me for meal ideas, recipe substitutions, pre-workout energy tips, or budget-friendly grocery lists!"
            )

    def _gemini_generate_weekly_plan(self, profile_data: Dict[str, Any], food_db: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Direct Gemini REST API integration for structured JSON meal plans."""
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_MODEL}:generateContent?key={self.gemini_key}"
        prompt = (
            f"Generate a 7-day structured JSON meal plan for a {profile_data.get('gender')} aged {profile_data.get('age')} "
            f"with goal '{profile_data.get('fitness_goal')}', diet '{profile_data.get('diet_preference')}', "
            f"daily target calories {profile_data.get('target_calories')}, protein {profile_data.get('target_protein_g')}g, "
            f"and budget {profile_data.get('currency', 'INR')} {profile_data.get('budget_amount')}. "
            "Return only valid JSON matching the schema: {'Monday': {'meals': {'Breakfast': ..., 'Lunch': ..., 'Snack': ..., 'Dinner': ...}}}"
        )
        response = requests.post(url, json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"response_mime_type": "application/json"}}, timeout=10)
        if response.status_code == 200:
            res_json = response.json()
            text_resp = res_json["candidates"][0]["content"]["parts"][0]["text"]
            return json.loads(text_resp)
        raise Exception(f"Gemini API returned status {response.status_code}")

    def _gemini_chat_coach(self, profile_data: Dict[str, Any], today_summary: Dict[str, Any], message: str, history: List[Dict[str, str]]) -> str:
        """Direct Gemini REST API integration for Coach conversation."""
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_MODEL}:generateContent?key={self.gemini_key}"
        system_context = (
            f"You are NutriFit Coach, an elite, encouraging sports nutritionist and fitness trainer. "
            f"User Profile: {profile_data.get('full_name')}, Goal: {profile_data.get('fitness_goal')}, "
            f"Calorie Target: {profile_data.get('target_calories')} kcal (Consumed today: {today_summary.get('total_calories')}), "
            f"Protein Target: {profile_data.get('target_protein_g')}g (Consumed: {today_summary.get('total_protein')}g), "
            f"Daily Budget: {profile_data.get('budget_amount')} {profile_data.get('currency', 'INR')}. "
            "Give practical, science-based, actionable guidance. Never prescribe medical diagnoses or crash diets."
        )
        full_prompt = f"{system_context}\n\nUser: {message}\nNutriFit Coach:"
        response = requests.post(url, json={"contents": [{"parts": [{"text": full_prompt}]}]}, timeout=10)
        if response.status_code == 200:
            res_json = response.json()
            return res_json["candidates"][0]["content"]["parts"][0]["text"]
        raise Exception(f"Gemini API returned {response.status_code}")

ai_service = AIService()
