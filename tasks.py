import asyncio
import time
import logging
from aiogram import Bot
from db import DB_NAME
from config import config
import aiosqlite

logger = logging.getLogger(__name__)

async def check_and_lock_profiles(bot: Bot):
    """
    Checks for temp profiles older than 24 hours and locks them.
    Also sends them to the gender channels.
    """
    logger.info("Checking for profiles to lock...")
    
    current_time = int(time.time())
    cutoff_time = current_time - (24 * 60 * 60) # 24 hours ago
    
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        # Find profiles that are 'temp' and created before cutoff
        async with db.execute("""
            SELECT p.*, u.gender, u.full_name, u.username 
            FROM profiles p
            JOIN users u ON p.user_id = u.user_id
            WHERE p.status = 'temp' AND p.created_at < ?
        """, (cutoff_time,)) as cursor:
            profiles = await cursor.fetchall()
            
        for profile in profiles:
            user_id = profile['user_id']
            
            # Lock profile
            await db.execute("UPDATE profiles SET status = 'locked', locked_at = ? WHERE user_id = ?", (current_time, user_id))
            await db.commit()
            
            # Send to Gender Channel
            channel_id = config.male_channel_id if profile['gender'] == 'Male' else config.female_channel_id
            
            if channel_id:
                caption = (
                    f"#{profile['gender']}\n"
                    f"نام: {profile['name']}\n"
                    f"سن: {profile['age']}\n"
                    f"شهر: {profile['location']}\n"
                    f"بیو: {profile['bio']}\n"
                    f"رابطه: {profile['relationship_type']}\n"
                    f"ID: {user_id}"
                )
                try:
                    await bot.send_photo(channel_id, profile['photo_file_id'], caption=caption)
                    logger.info(f"Profile {user_id} locked and sent to channel.")
                except Exception as e:
                    logger.error(f"Failed to send profile {user_id} to channel: {e}")
            
            # Notify User
            try:
                await bot.send_message(user_id, "🔒 پروفایل شما پس از ۲۴ ساعت قفل شد و اکنون در لیست تطابق قرار گرفت.")
            except:
                pass

async def check_match_expiration(bot: Bot):
    """
    Checks for expired matches and cancels them.
    """
    logger.info("Checking for expired matches...")
    current_time = int(time.time())
    
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        # Find matches that are expired
        # status must be 'accepted' (waiting for payment) or 'pending'?
        # Prompt says "After payment request".
        async with db.execute("""
            SELECT match_id, male_id, female_id 
            FROM matches 
            WHERE status = 'accepted' AND expiration_time > 0 AND expiration_time < ?
        """, (current_time,)) as cursor:
            expired_matches = await cursor.fetchall()
            
        for match in expired_matches:
            match_id = match['match_id']
            
            # Cancel match
            await db.execute("UPDATE matches SET status = 'expired' WHERE match_id = ?", (match_id,))
            
            # Log to match history
            await db.execute("""
                INSERT INTO match_history (user1_id, user2_id, status, timestamp)
                VALUES (?, ?, 'expired', ?)
            """, (match['male_id'], match['female_id'], current_time))
            
            await db.commit()
            
            # Notify users
            msg = "❌ مهلت پرداخت برای تطابق شما به پایان رسید و تطابق لغو شد."
            try:
                await bot.send_message(match['male_id'], msg)
                await bot.send_message(match['female_id'], msg)
            except: pass
            
            logger.info(f"Match {match_id} expired.")

async def scheduler(bot: Bot):
    while True:
        await asyncio.sleep(60 * 60) # Every hour
        await check_and_lock_profiles(bot)
        await check_match_expiration(bot)
