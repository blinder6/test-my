import asyncio
import logging
import time
from db import get_all_unmatched_profiles, create_match, has_matched_before, get_user_trust_score
from config import config
from aiogram import Bot
from keyboards import get_match_accept_keyboard

logger = logging.getLogger(__name__)

async def run_matching_engine(bot: Bot):
    """
    Runs the matching logic to pair compatible users.
    Implements a SMART scoring system and V2 Hardened features (Anti-Repeat, Fair Queue).
    """
    logger.info("Starting SMART matching cycle...")
    
    profiles = await get_all_unmatched_profiles()
    
    # Normalize gender for processing
    for p in profiles:
        p['_gender_lower'] = p['gender'].lower() if p.get('gender') else 'unknown'
        # Calculate priority score: Wait time (hours) + Trust Score
        wait_time_hours = (int(time.time()) - (p.get('joined_at') or int(time.time()))) / 3600
        trust_score = p.get('trust_score', 100)
        p['_priority_score'] = wait_time_hours + trust_score

    # Sort profiles by priority score descending (Higher score = Higher priority)
    profiles.sort(key=lambda x: x['_priority_score'], reverse=True)

    males = [p for p in profiles if p['_gender_lower'] in ['male', 'm', 'آقا', 'مرد']]
    females = [p for p in profiles if p['_gender_lower'] in ['female', 'f', 'خانم', 'زن']]
    
    logger.info(f"Found {len(males)} males and {len(females)} females waiting for match.")
    
    matched_users = set()
    
    for male in males:
        if male['user_id'] in matched_users:
            continue
            
        best_match = None
        best_score = -1
        
        for female in females:
            if female['user_id'] in matched_users:
                continue
            
            # --- V2: Anti-Repeat Check ---
            if await has_matched_before(male['user_id'], female['user_id']):
                continue

            # --- Compatibility Checks (Strict) ---
            
            # 1. Relationship Type (Strict)
            r_male = male.get('relationship_type', '')
            r_female = female.get('relationship_type', '')
            if r_male and r_female and r_male != r_female:
                continue
                
            # 2. Age Check (Strict & Mutual)
            try:
                m_age = int(male['age'])
                f_age = int(female['age'])
                
                if not (female['age_pref_min'] <= m_age <= female['age_pref_max']):
                    continue
                if not (male['age_pref_min'] <= f_age <= male['age_pref_max']):
                    continue
            except (ValueError, KeyError, TypeError):
                continue 
            
            # --- SMART Scoring (Higher is better) ---
            score = 0
            
            # 1. Location Match (High Value)
            if male.get('location') and female.get('location'):
                if male['location'] == female['location']:
                    score += 50
                elif male['location'] in female['location'] or female['location'] in male['location']:
                    score += 25 # Partial location match
            
            # 2. Age Proximity (Closer is better)
            age_diff = abs(m_age - f_age)
            score += max(0, 20 - age_diff) # Up to 20 points for same age, decreases by 1 per year difference
            
            # 3. Bio Similarity (Simple Keyword Matching)
            m_bio = (male.get('bio') or "").lower().split()
            f_bio = (female.get('bio') or "").lower().split()
            common_words = set(m_bio) & set(f_bio)
            score += len(common_words) * 2 # 2 points per common word
            
            # 4. Desired Bio Matching
            # Check if Male's desires match Female's bio
            m_desires = (male.get('desired_bio') or "").lower().split()
            if m_desires:
                matches = set(m_desires) & set(f_bio)
                score += len(matches) * 5 # 5 points per matched desire
                
            # Check if Female's desires match Male's bio
            f_desires = (female.get('desired_bio') or "").lower().split()
            if f_desires:
                matches = set(f_desires) & set(m_bio)
                score += len(matches) * 5
            
            # Base score
            score += 10
            
            if score > best_score:
                best_score = score
                best_match = female
        
        if best_match:
            female = best_match
            
            # Create Match (Status: pending)
            match_id = await create_match(male['user_id'], female['user_id'])
            
            matched_users.add(male['user_id'])
            matched_users.add(female['user_id'])
            
            logger.info(f"Smart Match found! ID: {match_id} (Male: {male['user_id']}, Female: {female['user_id']}) Score: {best_score}")
            
            # Notify Users - Mutual Accept Flow
            
            msg_template = (
                "🎉 **یک پیشنهاد هوشمند!**\n\n"
                "سیستم هوشمند ما یک گزینه بسیار مناسب برای شما پیدا کرده است.\n"
                "مشخصات کلی:\n"
                "🎂 سن: {age}\n"
                "🏙 شهر: {location}\n"
                "📝 درباره: {bio}\n\n"
                "⚠️ آیا مایل به آشنایی هستید؟ (هر دو طرف باید تایید کنند)"
            )
            
            male_msg = msg_template.format(
                age=female['age'],
                location=female['location'],
                bio=(female.get('bio') or "")[:100] + "..."
            )
            
            female_msg = msg_template.format(
                age=male['age'],
                location=male['location'],
                bio=(male.get('bio') or "")[:100] + "..."
            )
            
            try:
                await bot.send_message(male['user_id'], male_msg, reply_markup=get_match_accept_keyboard(match_id))
                await bot.send_message(female['user_id'], female_msg, reply_markup=get_match_accept_keyboard(match_id))
            except Exception as e:
                logger.error(f"Failed to send match notification: {e}")
            
    logger.info("Matching cycle completed.")
