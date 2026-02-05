import aiosqlite
import time
from typing import Optional, List, Tuple
from pathlib import Path

# Use absolute path for DB to ensure it works in all environments (local/PythonAnywhere)
DB_NAME = str(Path(__file__).parent / "blind_date.db")

async def init_db():
    async with aiosqlite.connect(DB_NAME) as db:
        # Enable foreign keys
        await db.execute("PRAGMA foreign_keys = ON")
        
        # 1. USERS TABLE
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                full_name TEXT,
                phone_number TEXT,
                gender TEXT,
                role TEXT DEFAULT 'user',
                is_banned INTEGER DEFAULT 0,
                ban_until INTEGER DEFAULT 0,
                joined_at INTEGER,
                trust_score INTEGER DEFAULT 100,
                is_shadow_banned INTEGER DEFAULT 0,
                is_paused INTEGER DEFAULT 0
            )
        """)
        
        # Check for new columns in users and add if missing
        async with db.execute("PRAGMA table_info(users)") as cursor:
            columns = [row[1] for row in await cursor.fetchall()]
            if 'trust_score' not in columns:
                await db.execute("ALTER TABLE users ADD COLUMN trust_score INTEGER DEFAULT 100")
            if 'is_shadow_banned' not in columns:
                await db.execute("ALTER TABLE users ADD COLUMN is_shadow_banned INTEGER DEFAULT 0")
            if 'is_paused' not in columns:
                await db.execute("ALTER TABLE users ADD COLUMN is_paused INTEGER DEFAULT 0")

        # 2. PROFILES TABLE
        await db.execute("""
            CREATE TABLE IF NOT EXISTS profiles (
                user_id INTEGER PRIMARY KEY,
                name TEXT,
                age INTEGER,
                age_pref_min INTEGER,
                age_pref_max INTEGER,
                location TEXT,
                bio TEXT,
                desired_bio TEXT,
                relationship_type TEXT,
                photo_file_id TEXT,
                status TEXT DEFAULT 'temp',
                locked_at INTEGER DEFAULT 0,
                created_at INTEGER,
                review_reason TEXT,
                FOREIGN KEY(user_id) REFERENCES users(user_id)
            )
        """)
        
        # Check for new columns in profiles
        async with db.execute("PRAGMA table_info(profiles)") as cursor:
            columns = [row[1] for row in await cursor.fetchall()]
            if 'review_reason' not in columns:
                await db.execute("ALTER TABLE profiles ADD COLUMN review_reason TEXT")

        # 3. MATCHES TABLE
        await db.execute("""
            CREATE TABLE IF NOT EXISTS matches (
                match_id INTEGER PRIMARY KEY AUTOINCREMENT,
                male_id INTEGER,
                female_id INTEGER,
                status TEXT DEFAULT 'pending',
                created_at INTEGER,
                expiration_time INTEGER DEFAULT 0,
                FOREIGN KEY(male_id) REFERENCES users(user_id),
                FOREIGN KEY(female_id) REFERENCES users(user_id)
            )
        """)
        
        # Check for new columns in matches
        async with db.execute("PRAGMA table_info(matches)") as cursor:
            columns = [row[1] for row in await cursor.fetchall()]
            if 'expiration_time' not in columns:
                await db.execute("ALTER TABLE matches ADD COLUMN expiration_time INTEGER DEFAULT 0")

        # 4. SAVED PROFILES TABLE
        await db.execute("""
            CREATE TABLE IF NOT EXISTS saved_profiles (
                user_id INTEGER,
                target_id INTEGER,
                saved_at INTEGER,
                PRIMARY KEY (user_id, target_id),
                FOREIGN KEY(user_id) REFERENCES users(user_id),
                FOREIGN KEY(target_id) REFERENCES users(user_id)
            )
        """)

        # 5. MATCH HISTORY TABLE (New)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS match_history (
                history_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user1_id INTEGER,
                user2_id INTEGER,
                status TEXT, -- 'rejected', 'cancelled', 'expired', 'completed'
                timestamp INTEGER,
                FOREIGN KEY(user1_id) REFERENCES users(user_id),
                FOREIGN KEY(user2_id) REFERENCES users(user_id)
            )
        """)

        # 6. ADMIN ACTION LOGS TABLE (New)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS admin_action_logs (
                log_id INTEGER PRIMARY KEY AUTOINCREMENT,
                admin_id INTEGER,
                action_type TEXT,
                target_id INTEGER,
                details TEXT,
                timestamp INTEGER,
                FOREIGN KEY(admin_id) REFERENCES users(user_id)
            )
        """)

        # 7. USER REPORTS TABLE (New)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS user_reports (
                report_id INTEGER PRIMARY KEY AUTOINCREMENT,
                reporter_id INTEGER,
                target_id INTEGER,
                reason TEXT,
                status TEXT DEFAULT 'pending', -- 'pending', 'resolved', 'dismissed'
                timestamp INTEGER,
                FOREIGN KEY(reporter_id) REFERENCES users(user_id),
                FOREIGN KEY(target_id) REFERENCES users(user_id)
            )
        """)

        await db.commit()

async def add_user(user_id: int, username: str, full_name: str, phone_number: str, gender: str):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
            INSERT OR IGNORE INTO users (user_id, username, full_name, phone_number, gender, joined_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (user_id, username, full_name, phone_number, gender, int(time.time())))
        await db.commit()

async def get_user(user_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)) as cursor:
            return await cursor.fetchone()

async def get_all_user_ids():
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("SELECT user_id FROM users") as cursor:
            rows = await cursor.fetchall()
            return [row[0] for row in rows]

async def count_admins():
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("SELECT COUNT(*) FROM users WHERE role IN ('admin', 'owner', 'creator')") as cursor:
            return (await cursor.fetchone())[0]

async def get_privileged_users() -> List[int]:
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("SELECT user_id FROM users WHERE role IN ('admin', 'owner')") as cursor:
            rows = await cursor.fetchall()
            return [row[0] for row in rows]

async def update_user_role(user_id: int, role: str):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("UPDATE users SET role = ? WHERE user_id = ?", (role, user_id))
        await db.commit()

async def add_user_manual(user_id: int, gender: str, full_name: str = "Manual User"):
    # This is for manually adding a user or updating their gender/name if they exist
    async with aiosqlite.connect(DB_NAME) as db:
        # Check if user exists
        async with db.execute("SELECT user_id FROM users WHERE user_id = ?", (user_id,)) as cursor:
            exists = await cursor.fetchone()
        
        current_time = int(time.time())
        if exists:
            await db.execute("UPDATE users SET gender = ?, full_name = ? WHERE user_id = ?", (gender, full_name, user_id))
        else:
            # We don't have other details, so we insert defaults
            await db.execute("""
                INSERT INTO users (user_id, username, full_name, phone_number, gender, joined_at)
                VALUES (?, '', ?, '', ?, ?)
            """, (user_id, full_name, gender, current_time))
            
            # Also create a default profile entry so they appear in lists/search
            # We use default values for required fields
            await db.execute("""
                INSERT OR IGNORE INTO profiles 
                (user_id, name, age, age_pref_min, age_pref_max, location, bio, relationship_type, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                user_id, full_name, 25, 18, 99, 'Unknown', 'Manually added by admin', 'Doosti', 'locked', current_time
            ))
            
        await db.commit()

async def get_saved_profiles(user_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT u.*, p.* 
            FROM saved_profiles s
            JOIN users u ON s.target_id = u.user_id
            LEFT JOIN profiles p ON u.user_id = p.user_id
            WHERE s.user_id = ?
        """, (user_id,)) as cursor:
            return await cursor.fetchall()

async def add_saved_profile(user_id: int, target_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
            INSERT OR IGNORE INTO saved_profiles (user_id, target_id, saved_at)
            VALUES (?, ?, ?)
        """, (user_id, target_id, int(time.time())))
        await db.commit()

async def remove_saved_profile(user_id: int, target_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("DELETE FROM saved_profiles WHERE user_id = ? AND target_id = ?", (user_id, target_id))
        await db.commit()

async def get_user_for_search(user_id: int, target_gender: Optional[str] = None):
    # Get a specific user, optionally filtering by gender if provided
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        query = "SELECT u.*, p.* FROM users u LEFT JOIN profiles p ON u.user_id = p.user_id WHERE u.user_id = ?"
        params = [user_id]
        
        if target_gender:
            query += " AND u.gender = ?"
            params.append(target_gender)
            
        async with db.execute(query, tuple(params)) as cursor:
            return await cursor.fetchone()

async def save_profile(data: dict):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
            INSERT OR REPLACE INTO profiles 
            (user_id, name, age, age_pref_min, age_pref_max, location, bio, desired_bio, relationship_type, photo_file_id, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data['user_id'], data['name'], data['age'], data['age_pref_min'], data['age_pref_max'],
            data['location'], data['bio'], data['desired_bio'], data['relationship_type'],
            data['photo_file_id'], 'temp', int(time.time())
        ))
        await db.commit()

async def get_profile(user_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM profiles WHERE user_id = ?", (user_id,)) as cursor:
            return await cursor.fetchone()

async def update_profile_status(user_id: int, status: str):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("UPDATE profiles SET status = ? WHERE user_id = ?", (status, user_id))
        await db.commit()

async def get_pending_profiles():
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT u.user_id, u.full_name, u.gender, p.*
            FROM users u
            JOIN profiles p ON u.user_id = p.user_id
            WHERE p.status = 'pending_review'
        """) as cursor:
            return await cursor.fetchall()

async def lock_profile(user_id: int):
    # Deprecated or specific use case? 
    # V2 says: "All new or edited profiles: status = PENDING_REVIEW".
    # So lock_profile might be used after approval?
    # Or maybe "locked" means "approved and ready for matching"?
    # Let's assume 'locked' = Ready/Active (weird naming from V1 but stick to it if consistent).
    # Actually V1 used 'locked' for "Active/Shown".
    # V2 introduces 'pending_review'. 
    # So flow: Temp -> Pending Review -> Approved (Locked/Active) -> ...
    await update_profile_status(user_id, 'locked')

async def create_match(male_id: int, female_id: int) -> int:
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute("""
            INSERT INTO matches (male_id, female_id, created_at)
            VALUES (?, ?, ?)
        """, (male_id, female_id, int(time.time())))
        await db.commit()
        return cursor.lastrowid

async def get_match(match_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM matches WHERE match_id = ?", (match_id,)) as cursor:
            return await cursor.fetchone()

async def confirm_match(match_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("UPDATE matches SET status = 'confirmed' WHERE match_id = ?", (match_id,))
        await db.commit()

async def get_active_match(user_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT * FROM matches 
            WHERE (male_id = ? OR female_id = ?) AND status = 'confirmed'
        """, (user_id, user_id)) as cursor:
            return await cursor.fetchone()

async def get_full_profile(user_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT u.user_id, u.username, u.full_name, u.gender, u.phone_number,
                   p.name, p.age, p.age_pref_min, p.age_pref_max, p.location, 
                   p.bio, p.desired_bio, p.relationship_type, p.photo_file_id, p.status, p.locked_at
            FROM users u
            LEFT JOIN profiles p ON u.user_id = p.user_id
            WHERE u.user_id = ?
        """, (user_id,)) as cursor:
            return await cursor.fetchone()

async def get_all_full_profiles():
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT u.user_id, u.username, u.full_name, u.gender, u.phone_number,
                   p.name, p.age, p.age_pref_min, p.age_pref_max, p.location, 
                   p.bio, p.desired_bio, p.relationship_type, p.photo_file_id
            FROM users u
            LEFT JOIN profiles p ON u.user_id = p.user_id
        """) as cursor:
            return await cursor.fetchall()

async def get_all_unmatched_profiles():
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT u.user_id, u.gender, u.joined_at, u.trust_score, p.age, p.age_pref_min, p.age_pref_max, p.relationship_type, p.location
            FROM users u
            JOIN profiles p ON u.user_id = p.user_id
            WHERE p.status = 'locked'
            AND u.is_paused = 0
            AND u.is_shadow_banned = 0
            AND u.user_id NOT IN (SELECT male_id FROM matches UNION SELECT female_id FROM matches)
        """) as cursor:
            return await cursor.fetchall()

async def get_users_paginated(offset: int, limit: int, gender_filter: Optional[str] = None):
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        query = """
            SELECT u.user_id, u.full_name, u.gender, p.name, p.age, p.location, p.photo_file_id
            FROM users u
            LEFT JOIN profiles p ON u.user_id = p.user_id
        """
        params = []
        if gender_filter:
            query += " WHERE u.gender = ?"
            params.append(gender_filter)
            
        query += " ORDER BY u.joined_at DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        
        async with db.execute(query, tuple(params)) as cursor:
            return await cursor.fetchall()

async def count_users(gender_filter: Optional[str] = None) -> int:
    async with aiosqlite.connect(DB_NAME) as db:
        query = "SELECT COUNT(*) FROM users"
        params = []
        if gender_filter:
            query += " WHERE gender = ?"
            params.append(gender_filter)
        async with db.execute(query, tuple(params)) as cursor:
            return (await cursor.fetchone())[0]

async def delete_user_full(user_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        # Delete from all tables
        await db.execute("DELETE FROM saved_profiles WHERE user_id = ? OR target_id = ?", (user_id, user_id))
        await db.execute("DELETE FROM matches WHERE male_id = ? OR female_id = ?", (user_id, user_id))
        await db.execute("DELETE FROM profiles WHERE user_id = ?", (user_id,))
        await db.execute("DELETE FROM users WHERE user_id = ?", (user_id,))
        await db.execute("DELETE FROM match_history WHERE user1_id = ? OR user2_id = ?", (user_id, user_id))
        await db.execute("DELETE FROM user_reports WHERE reporter_id = ? OR target_id = ?", (user_id, user_id))
        await db.commit()

# --- V2 New Functions ---

async def has_matched_before(user1_id: int, user2_id: int) -> bool:
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("""
            SELECT 1 FROM match_history 
            WHERE (user1_id = ? AND user2_id = ?) OR (user1_id = ? AND user2_id = ?)
        """, (user1_id, user2_id, user2_id, user1_id)) as cursor:
            return await cursor.fetchone() is not None

async def add_to_match_history(user1_id: int, user2_id: int, status: str):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
            INSERT INTO match_history (user1_id, user2_id, status, timestamp)
            VALUES (?, ?, ?, ?)
        """, (user1_id, user2_id, status, int(time.time())))
        await db.commit()

async def get_user_trust_score(user_id: int) -> int:
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("SELECT trust_score FROM users WHERE user_id = ?", (user_id,)) as cursor:
            result = await cursor.fetchone()
            return result[0] if result else 100

async def update_trust_score(user_id: int, delta: int):
    async with aiosqlite.connect(DB_NAME) as db:
        # Ensure score stays within reasonable bounds (e.g., 0 to 100)
        await db.execute("""
            UPDATE users 
            SET trust_score = MAX(0, MIN(100, trust_score + ?)) 
            WHERE user_id = ?
        """, (delta, user_id))
        await db.commit()

async def is_shadow_banned(user_id: int) -> bool:
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("SELECT is_shadow_banned FROM users WHERE user_id = ?", (user_id,)) as cursor:
            result = await cursor.fetchone()
            return bool(result[0]) if result else False

async def log_admin_action(admin_id: int, action_type: str, target_id: int, details: str):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
            INSERT INTO admin_action_logs (admin_id, action_type, target_id, details, timestamp)
            VALUES (?, ?, ?, ?, ?)
        """, (admin_id, action_type, target_id, details, int(time.time())))
        await db.commit()

async def add_report(reporter_id: int, target_id: int, reason: str):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
            INSERT INTO user_reports (reporter_id, target_id, reason, timestamp)
            VALUES (?, ?, ?, ?)
        """, (reporter_id, target_id, reason, int(time.time())))
        await db.commit()

async def update_match_status(match_id: int, status: str):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("UPDATE matches SET status = ? WHERE match_id = ?", (status, match_id))
        await db.commit()
