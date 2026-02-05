import asyncio
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, ReplyKeyboardRemove, CallbackQuery
from aiogram.fsm.context import FSMContext
import aiosqlite
from config import config
from states import AdminState
from keyboards import get_admin_panel_keyboard, get_owner_panel_keyboard, get_cancel_keyboard, get_pagination_keyboard, get_admin_user_action_keyboard
from db import get_all_full_profiles, count_admins, update_user_role, get_user, get_match, confirm_match, add_user_manual, get_all_user_ids, get_users_paginated, count_users, delete_user_full, get_user_for_search, update_profile_status, log_admin_action, update_trust_score, is_shadow_banned
from helpers import is_admin, is_owner, is_creator
from keyboards import get_admin_panel_keyboard, get_owner_panel_keyboard, get_cancel_keyboard, get_pagination_keyboard, get_admin_user_action_keyboard, get_report_reason_keyboard, get_shadow_ban_keyboard
from commands import set_user_specific_commands

router = Router()

@router.message(F.text == "👮 پنل ادمین")
async def admin_panel(message: Message):
    if not await is_admin(message.from_user.id):
        return
    await message.answer("👮 **پنل ادمین**\nلطفاً یکی از گزینه‌های زیر را انتخاب کنید:", reply_markup=get_admin_panel_keyboard())

@router.message(F.text == "👑 پنل مدیریت")
async def owner_panel(message: Message):
    if not await is_owner(message.from_user.id) and not await is_creator(message.from_user.id):
        return
    await message.answer("👑 **پنل مدیریت (مالک)**\nلطفاً یکی از گزینه‌های زیر را انتخاب کنید:", reply_markup=get_owner_panel_keyboard())

@router.message(F.text == "📊 آمار ربات")
async def show_stats(message: Message):
    if not await is_admin(message.from_user.id):
        return
    
    # Query DB for actual stats
    total_users = await count_users()
    male_users = await count_users('male')
    female_users = await count_users('female')
    
    async with aiosqlite.connect("blind_date.db") as db:
        async with db.execute("SELECT COUNT(*) FROM matches") as cursor:
            match_count = (await cursor.fetchone())[0]
            
    stats_text = (
        "📊 **آمار تفصیلی ربات**:\n\n"
        f"👥 کل کاربران: {total_users}\n"
        f"👨 آقایان: {male_users}\n"
        f"👩 خانم‌ها: {female_users}\n"
        f"💞 تطابق‌های انجام شده: {match_count}\n"
        f"✅ وضعیت سرور: آنلاین و آماده"
    )
    await message.answer(stats_text)

@router.message(F.text == "📋 لیست کاربران")
async def list_users(message: Message):
    if not await is_admin(message.from_user.id):
        return

    # Show last 10 users with details
    users = await get_users_paginated(0, 10, None)
    total_users = await count_users()
    
    if not users:
        await message.answer("❌ کاربری یافت نشد.")
        return
        
    text = f"📋 **لیست کاربران اخیر** (کل: {total_users} نفر):\n\n"
    
    for user in users:
        name = user['name'] if user['name'] else user['full_name']
        age = user['age'] if user['age'] else "??"
        gender = "آقا" if user['gender'] == 'male' else "خانم" if user['gender'] == 'female' else user['gender']
        
        text += f"🆔 `{user['user_id']}` | {name} | {gender} | {age} ساله\n"
        
    text += "\nℹ️ برای مشاهده جزئیات کامل کاربر از دستور زیر استفاده کنید:\n`/user_info USER_ID`"
    
    await message.answer(text)

@router.message(Command("user_info"))
async def cmd_user_info(message: Message):
    if not await is_admin(message.from_user.id):
        return
        
    args = message.text.split()
    if len(args) != 2:
        await message.answer("فرمت صحیح: /user_info USER_ID")
        return
        
    try:
        user_id = int(args[1])
        user = await get_user_for_search(user_id)
        
        if not user:
            await message.answer("❌ کاربر یافت نشد.")
            return
            
        # Prepare full details
        name = user['name'] if user['name'] else user['full_name']
        age = user['age'] if user['age'] else "نامشخص"
        gender = "آقا" if user['gender'] == 'male' else "خانم" if user['gender'] == 'female' else user['gender']
        city = user['location'] if user['location'] else "نامشخص"
        bio = user['bio'] if user['bio'] else "---"
        username = f"@{user['username']}" if user['username'] else "ندارد"
        phone = user['phone_number'] if user['phone_number'] else "ندارد"
        joined_at = user['joined_at'] # Can format if needed, but raw is okay for now
        role = user['role']
        
        info_text = (
            f"👤 **مشخصات کامل کاربر {user_id}**\n\n"
            f"📛 نام: {name}\n"
            f"⚧ جنسیت: {gender}\n"
            f"🎂 سن: {age}\n"
            f"🏙 شهر: {city}\n"
            f"📱 شماره: {phone}\n"
            f"🆔 یوزرنیم: {username}\n"
            f"👑 نقش: {role}\n"
            f"📝 بیو: {bio}\n"
        )
        
        if user['photo_file_id']:
            await message.answer_photo(user['photo_file_id'], caption=info_text)
        else:
            await message.answer(info_text)
            
    except ValueError:
        await message.answer("آیدی باید عدد باشد.")

@router.message(F.text == "📢 ارسال همگانی")
async def broadcast_menu(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    
    await message.answer(
        "📢 **ارسال همگانی**\n\n"
        "لطفاً پیام خود را ارسال کنید.\n"
        "این پیام (متن، عکس، ویس، ویدیو، یا فوروارد) برای همه کاربران ارسال خواهد شد.",
        reply_markup=get_cancel_keyboard()
    )
    await state.set_state(AdminState.waiting_for_announcement)

@router.message(AdminState.waiting_for_announcement)
async def process_announcement(message: Message, state: FSMContext):
    if message.text == "❌ انصراف":
        await message.answer("عملیات لغو شد.", reply_markup=get_admin_panel_keyboard())
        await state.clear()
        return

    users = await get_all_user_ids()
    count = 0
    errors = 0
    
    status_msg = await message.answer(f"⏳ در حال ارسال پیام به {len(users)} کاربر...")
    
    for user_id in users:
        try:
            # Use send_copy to support all message types (text, photo, voice, etc.)
            await message.send_copy(chat_id=user_id)
            count += 1
            if count % 20 == 0:
                await asyncio.sleep(1) # Rate limit
        except Exception:
            errors += 1
            
    await status_msg.edit_text(
        f"✅ پایان ارسال همگانی.\n\n"
        f"📤 موفق: {count}\n"
        f"❌ ناموفق: {errors}"
    )
    await state.clear()

@router.message(Command("confirm"))
async def cmd_confirm(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return

    try:
        args = message.text.split()
        if len(args) != 2:
            await message.answer("فرمت صحیح: /confirm MATCH_ID")
            return
            
        match_id = int(args[1])
        match = await get_match(match_id)
        
        if not match:
            await message.answer("کد تطابق یافت نشد.")
            return
            
        if match['status'] == 'confirmed':
            await message.answer("این تطابق قبلاً تایید شده است.")
            return
            
        await state.update_data(confirm_match_id=match_id)
        await message.answer("لطفاً آیدی کانال خصوصی را وارد کنید (مثال: -1003323119928) که کاربران به آن اضافه شوند:", reply_markup=get_cancel_keyboard())
        await state.set_state(AdminState.waiting_for_confirm_channel_id)
            
    except ValueError:
        await message.answer("آیدی باید عدد باشد.")

@router.message(AdminState.waiting_for_confirm_channel_id)
async def process_confirm_channel(message: Message, state: FSMContext):
    if message.text == "❌ انصراف":
        await message.answer("عملیات لغو شد.", reply_markup=get_admin_panel_keyboard())
        await state.clear()
        return

    data = await state.get_data()
    match_id = data.get('confirm_match_id')
    
    if not match_id:
        await message.answer("خطا در یافتن شناسه تطابق. لطفاً مجدداً تلاش کنید.")
        await state.clear()
        return

    try:
        channel_id = int(message.text)
        
        match = await get_match(match_id)
        if not match:
             await message.answer("تطابق یافت نشد.")
             await state.clear()
             return

        await confirm_match(match_id)
        
        # Notify users
        male_id = match['male_id']
        female_id = match['female_id']
        
        # Create Invite Link
        try:
            # Create a one-time use link or limited uses.
            # member_limit=1 means 1 person can join. We need 2 people to join?
            # Or send same link to both? If limit=1, second person can't join.
            # So create 2 links or 1 link with limit 2.
            # Let's create separate links for safety and tracking if needed.
            
            invite_link_1 = await message.bot.create_chat_invite_link(channel_id, member_limit=1)
            invite_link_2 = await message.bot.create_chat_invite_link(channel_id, member_limit=1)
            
            link1 = invite_link_1.invite_link
            link2 = invite_link_2.invite_link
            
            msg_base = "✅ تبریک! پرداخت شما تایید شد.\nشما می‌توانید از طریق لینک زیر وارد کانال خصوصی شوید:\n"
            
            await message.bot.send_message(male_id, f"{msg_base}{link1}")
            await message.bot.send_message(female_id, f"{msg_base}{link2}")
            
            # Send couple info to FINAL_PRIVATE_CHANNEL_ID
            if config.final_private_channel_id:
                try:
                    male_user = await get_user(male_id)
                    female_user = await get_user(female_id)
                    
                    male_name = male_user.get('name') or male_user.get('full_name') or "Unknown"
                    female_name = female_user.get('name') or female_user.get('full_name') or "Unknown"
                    
                    couple_text = (
                        f"💞 **تطابق موفق جدید**\n\n"
                        f"🤵‍♂️ آقا: {male_name} (ID: {male_id})\n"
                        f"👩‍💼 خانم: {female_name} (ID: {female_id})\n"
                        f"🔗 کانال: {channel_id}\n"
                        f"📅 کد تطابق: {match_id}"
                    )
                    await message.bot.send_message(config.final_private_channel_id, couple_text)
                except Exception as e:
                    print(f"Failed to send to final channel: {e}")

            await message.answer(f"✅ تطابق {match_id} تایید شد و لینک‌های اختصاصی برای کاربران ارسال گردید.")
            
        except Exception as e:
            await message.answer(f"❌ خطا در ایجاد لینک دعوت یا ارسال پیام: {e}\nمطمئن شوید ربات در کانال ادمین است و دسترسی ایجاد لینک دارد.")
            # Even if link fails, we confirmed the match in DB.
            
    except ValueError:
        await message.answer("❌ لطفاً یک عدد معتبر برای آیدی کانال وارد کنید.")
        return
        
    await state.clear()

@router.message(F.text == "📢 برادکست پروفایل‌ها")
async def request_broadcast_channel(message: Message, state: FSMContext):
    if not await is_creator(message.from_user.id):
        await message.answer("❌ این قابلیت فقط برای سازنده ربات در دسترس است.")
        return
    
    await message.answer(
        "📢 **برادکست پروفایل‌ها به کانال**\n\n"
        "لطفاً آیدی عددی کانال مقصد را وارد کنید (مثال: -100123456789).\n"
        "توجه: ربات باید در آن کانال ادمین باشد.",
        reply_markup=get_cancel_keyboard()
    )
    await state.set_state(AdminState.waiting_for_channel_id)

@router.message(AdminState.waiting_for_channel_id)
async def process_broadcast_channel(message: Message, state: FSMContext):
    if message.text == "❌ انصراف":
        await message.answer("عملیات لغو شد.", reply_markup=get_owner_panel_keyboard())
        await state.clear()
        return

    try:
        channel_id = int(message.text)
    except ValueError:
        await message.answer("❌ لطفاً یک عدد معتبر وارد کنید (یا انصراف دهید).")
        return

    users = await get_all_full_profiles()
    if not users:
        await message.answer("❌ کاربری یافت نشد.", reply_markup=get_owner_panel_keyboard())
        await state.clear()
        return

    await message.answer(f"⏳ در حال ارسال {len(users)} پروفایل به کانال {channel_id}...", reply_markup=get_owner_panel_keyboard())
    
    count = 0
    errors = 0
    
    for user in users:
        # Construct profile text
        name = user['name'] if user['name'] else user['full_name']
        age = user['age'] if user['age'] else "نامشخص"
        city = user['location'] if user['location'] else "نامشخص"
        bio = user['bio'] if user['bio'] else "..."
        gender = "آقا" if user['gender'] == 'male' else "خانم" if user['gender'] == 'female' else user['gender']
        
        caption = (
            f"👤 **پروفایل کاربری**\n\n"
            f"📛 نام: {name}\n"
            f"⚧ جنسیت: {gender}\n"
            f"🎂 سن: {age}\n"
            f"🏙 شهر: {city}\n"
            f"📝 درباره: {bio}\n"
            f"🆔 کد کاربر: {user['user_id']}\n"
        )
        
        try:
            if user['photo_file_id']:
                await message.bot.send_photo(channel_id, user['photo_file_id'], caption=caption)
            else:
                await message.bot.send_message(channel_id, caption)
            count += 1
            await asyncio.sleep(1.5) # Avoid flood limits (Telegram limits ~20 msgs/min for same chat, actually 30/sec global but better safe)
        except Exception as e:
            errors += 1
            # print(f"Failed to send profile {user['user_id']}: {e}")
            
    await message.answer(
        f"✅ پایان ارسال.\n"
        f"📤 موفق: {count}\n"
        f"❌ ناموفق: {errors}",
        reply_markup=get_owner_panel_keyboard()
    )
    await state.clear()

@router.message(Command("stats"))
async def cmd_stats(message: Message):
    await show_stats(message)

@router.message(Command("ban"))
@router.message(F.text == "🚫 مسدود کردن کاربر")
async def cmd_ban(message: Message):
    if not await is_admin(message.from_user.id):
        return
    
    if message.text == "🚫 مسدود کردن کاربر":
         await message.answer("برای مسدود کردن، از دستور زیر استفاده کنید:\n/ban USER_ID [HOURS]")
         return
        
    args = message.text.split()
    if len(args) < 2:
        await message.answer("فرمت صحیح: /ban USER_ID [HOURS]")
        return
        
    try:
        user_id = int(args[1])
        hours = int(args[2]) if len(args) > 2 else 24 * 365 * 10 # Default 10 years
        
        import time
        ban_until = int(time.time()) + (hours * 3600)
        
        async with aiosqlite.connect("blind_date.db") as db:
            await db.execute("UPDATE users SET is_banned = 1, ban_until = ? WHERE user_id = ?", (ban_until, user_id))
            await db.commit()
            
        await message.answer(f"کاربر {user_id} به مدت {hours} ساعت مسدود شد.")
    except ValueError:
        await message.answer("آیدی باید عدد باشد.")

@router.message(Command("unban"))
@router.message(F.text == "✅ رفع مسدودیت")
async def cmd_unban(message: Message):
    if not await is_admin(message.from_user.id):
        return
        
    if message.text == "✅ رفع مسدودیت":
         await message.answer("برای رفع مسدودیت، از دستور زیر استفاده کنید:\n/unban USER_ID")
         return
         
    args = message.text.split()
    if len(args) != 2:
        await message.answer("فرمت صحیح: /unban USER_ID")
        return
        
    try:
        user_id = int(args[1])
        
        async with aiosqlite.connect("blind_date.db") as db:
            await db.execute("UPDATE users SET is_banned = 0, ban_until = 0 WHERE user_id = ?", (user_id,))
            await db.commit()
            
        await message.answer(f"کاربر {user_id} رفع مسدودیت شد.")
    except ValueError:
        await message.answer("آیدی باید عدد باشد.")

@router.message(Command("force_match"))
async def cmd_force_match(message: Message):
    if not await is_owner(message.from_user.id):
        return
    
    await message.answer("🔄 شروع فرآیند تطابق یابی دستی...")
    from matching_engine import run_matching_engine
    await run_matching_engine(message.bot)
    await message.answer("✅ فرآیند تطابق یابی پایان یافت.")

@router.message(Command("add_admin"))
@router.message(F.text == "➕ افزودن ادمین")
async def cmd_add_admin(message: Message):
    if not await is_owner(message.from_user.id):
        return

    if message.text == "➕ افزودن ادمین":
        await message.answer("برای افزودن ادمین، از دستور زیر استفاده کنید:\n/add_admin USER_ID")
        return

    admin_count = await count_admins()
    if admin_count >= 10:
        await message.answer("❌ تعداد ادمین‌ها به حداکثر (۱۰ نفر) رسیده است.")
        return

    args = message.text.split()
    if len(args) != 2:
        await message.answer("فرمت صحیح: /add_admin USER_ID")
        return

    try:
        new_admin_id = int(args[1])
        await update_user_role(new_admin_id, 'admin')
        await set_user_specific_commands(message.bot, new_admin_id, 'admin')
        await message.answer(f"✅ کاربر {new_admin_id} به عنوان ادمین اضافه شد.")
    except ValueError:
        await message.answer("آیدی باید عدد باشد.")

@router.message(Command("remove_admin"))
@router.message(F.text == "➖ حذف ادمین")
async def cmd_remove_admin(message: Message):
    if not await is_owner(message.from_user.id):
        return

    if message.text == "➖ حذف ادمین":
        await message.answer("برای حذف ادمین، از دستور زیر استفاده کنید:\n/remove_admin USER_ID")
        return

    args = message.text.split()
    if len(args) != 2:
        await message.answer("فرمت صحیح: /remove_admin USER_ID")
        return

    try:
        admin_id = int(args[1])
        # Prevent removing Creator or Owner by mistake via this command if they are in DB
        # But 'update_user_role' just sets role.
        # Ideally we check if target is creator.
        target_user = await get_user(admin_id)
        if target_user and target_user['role'] == 'creator':
            await message.answer("❌ نمی‌توانید سازنده را حذف کنید.")
            return

        await update_user_role(admin_id, 'user')
        await set_user_specific_commands(message.bot, admin_id, 'user')
        await message.answer(f"✅ دسترسی ادمین {admin_id} گرفته شد.")
    except ValueError:
        await message.answer("آیدی باید عدد باشد.")

@router.message(Command("announce", "announcement"))
async def cmd_announce(message: Message):
    if not await is_admin(message.from_user.id):
        return

    text = message.text
    if text.startswith("/announcement"):
        text = text.replace("/announcement", "", 1).strip()
    else:
        text = text.replace("/announce", "", 1).strip()

    if not text:
        await message.answer("لطفاً متن پیام را وارد کنید. مثال: /announcement سلام به همه")
        return

    users = await get_all_user_ids()
    count = 0
    await message.answer(f"⏳ در حال ارسال پیام به {len(users)} کاربر...")

    for user_id in users:
        try:
            await message.bot.send_message(user_id, text)
            count += 1
            if count % 20 == 0:
                await asyncio.sleep(1) # Rate limit
        except Exception:
            pass # User might have blocked bot

    await message.answer(f"✅ پیام به {count} کاربر ارسال شد.")

@router.message(Command("add_user"))
async def cmd_add_user_manual(message: Message):
    if not await is_admin(message.from_user.id):
        return

    args = message.text.split()
    if len(args) < 3:
        await message.answer("فرمت صحیح: /add_user USER_ID GENDER\nGENDER: Male یا Female")
        return

    try:
        user_id = int(args[1])
        gender_input = args[2].lower()
        
        if gender_input in ['male', 'm', 'آقا', 'مرد']:
            gender = 'male'
        elif gender_input in ['female', 'f', 'خانم', 'زن']:
            gender = 'female'
        else:
            await message.answer("جنسیت نامعتبر است. (Male/Female)")
            return

        await add_user_manual(user_id, gender)
        await message.answer(f"✅ کاربر {user_id} با جنسیت {gender} اضافه/ویرایش شد.")
        
    except ValueError:
        await message.answer("آیدی باید عدد باشد.")

@router.message(Command("dm"))
async def cmd_dm(message: Message):
    if not await is_admin(message.from_user.id):
        return
        
    args = message.text.split(maxsplit=2)
    if len(args) < 3:
        await message.answer("فرمت صحیح: /dm USER_ID MESSAGE")
        return
        
    try:
        target_id = int(args[1])
        text = args[2]
        
        await message.bot.send_message(target_id, f"📩 **پیام از طرف مدیریت**:\n\n{text}")
        await message.answer(f"✅ پیام به کاربر {target_id} ارسال شد.")
    except Exception as e:
        await message.answer(f"❌ ارسال ناموفق: {e}")

@router.message(F.text == "➕ کاربر موجود")
async def start_add_user_manual(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
        
    await message.answer("🔢 لطفاً آیدی عددی (User ID) کاربر را وارد کنید:", reply_markup=get_cancel_keyboard())
    await state.set_state(AdminState.waiting_for_add_user_id)

@router.message(AdminState.waiting_for_add_user_id)
async def process_add_user_id(message: Message, state: FSMContext):
    if message.text == "❌ انصراف":
        await message.answer("عملیات لغو شد.")
        await state.clear()
        return

    if not message.text.isdigit():
        await message.answer("❌ لطفاً فقط عدد وارد کنید.")
        return
        
    user_id = int(message.text)
    await state.update_data(add_user_id=user_id)
    
    # Ask for Gender
    from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
    gender_kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="آقا"), KeyboardButton(text="خانم")],
            [KeyboardButton(text="❌ انصراف")]
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )
    
    await message.answer("👫 جنسیت کاربر را انتخاب کنید:", reply_markup=gender_kb)
    await state.set_state(AdminState.waiting_for_add_user_gender)

@router.message(AdminState.waiting_for_add_user_gender)
async def process_add_user_gender(message: Message, state: FSMContext):
    if message.text == "❌ انصراف":
        await message.answer("عملیات لغو شد.")
        await state.clear()
        return
        
    gender_map = {
        "آقا": "male",
        "خانم": "female",
        "مرد": "male",
        "زن": "female"
    }
    
    gender_input = message.text
    gender = gender_map.get(gender_input)
    
    if not gender:
        await message.answer("❌ جنسیت نامعتبر است. لطفاً از دکمه‌ها استفاده کنید.")
        return
        
    await state.update_data(add_user_gender=gender)
    await message.answer("📛 نام کاربر را وارد کنید:", reply_markup=get_cancel_keyboard())
    await state.set_state(AdminState.waiting_for_add_user_name)

@router.message(AdminState.waiting_for_add_user_name)
async def process_add_user_name(message: Message, state: FSMContext):
    if message.text == "❌ انصراف":
        await message.answer("عملیات لغو شد.")
        await state.clear()
        return
        
    await state.update_data(add_user_name=message.text)
    await message.answer("🎂 سن کاربر را وارد کنید (عدد):", reply_markup=get_cancel_keyboard())
    await state.set_state(AdminState.waiting_for_add_user_age)

@router.message(AdminState.waiting_for_add_user_age)
async def process_add_user_age(message: Message, state: FSMContext):
    if message.text == "❌ انصراف":
        await message.answer("عملیات لغو شد.")
        await state.clear()
        return
        
    if not message.text.isdigit():
        await message.answer("لطفاً فقط عدد وارد کنید.")
        return
        
    age = int(message.text)
    if age < 18 or age > 99:
        await message.answer("سن باید بین ۱۸ تا ۹۹ باشد.")
        return
        
    await state.update_data(add_user_age=age)
    await message.answer("🔢 حداقل سن مورد نظر برای همدم را وارد کنید (مثال: 20):", reply_markup=get_cancel_keyboard())
    await state.set_state(AdminState.waiting_for_add_user_age_pref_min)

@router.message(AdminState.waiting_for_add_user_age_pref_min)
async def process_add_user_age_pref_min(message: Message, state: FSMContext):
    if message.text == "❌ انصراف":
        await message.answer("عملیات لغو شد.")
        await state.clear()
        return

    if not message.text.isdigit():
        await message.answer("لطفاً فقط عدد وارد کنید.")
        return

    age_min = int(message.text)
    if age_min < 18 or age_min > 99:
        await message.answer("سن باید بین ۱۸ تا ۹۹ باشد.")
        return

    await state.update_data(add_user_age_pref_min=age_min)
    await message.answer("🔢 حداکثر سن مورد نظر برای همدم را وارد کنید (مثال: 35):", reply_markup=get_cancel_keyboard())
    await state.set_state(AdminState.waiting_for_add_user_age_pref_max)

@router.message(AdminState.waiting_for_add_user_age_pref_max)
async def process_add_user_age_pref_max(message: Message, state: FSMContext):
    if message.text == "❌ انصراف":
        await message.answer("عملیات لغو شد.")
        await state.clear()
        return

    if not message.text.isdigit():
        await message.answer("لطفاً فقط عدد وارد کنید.")
        return

    age_max = int(message.text)
    data = await state.get_data()
    age_min = data.get('add_user_age_pref_min')

    if age_max < age_min:
        await message.answer(f"حداکثر سن باید بزرگتر یا مساوی حداقل سن ({age_min}) باشد.")
        return

    if age_max > 99:
        await message.answer("سن نمی‌تواند بیشتر از ۹۹ باشد.")
        return

    await state.update_data(add_user_age_pref_max=age_max)
    await message.answer("🏙 شهر محل سکونت کاربر را وارد کنید:", reply_markup=get_cancel_keyboard())
    await state.set_state(AdminState.waiting_for_add_user_location)

@router.message(AdminState.waiting_for_add_user_location)
async def process_add_user_location(message: Message, state: FSMContext):
    if message.text == "❌ انصراف":
        await message.answer("عملیات لغو شد.")
        await state.clear()
        return
        
    await state.update_data(add_user_location=message.text)
    await message.answer("📝 بیوگرافی (توضیحات کوتاه) را وارد کنید:", reply_markup=get_cancel_keyboard())
    await state.set_state(AdminState.waiting_for_add_user_bio)

@router.message(AdminState.waiting_for_add_user_bio)
async def process_add_user_bio(message: Message, state: FSMContext):
    if message.text == "❌ انصراف":
        await message.answer("عملیات لغو شد.")
        await state.clear()
        return
        
    await state.update_data(add_user_bio=message.text)
    await message.answer("📝 معیارهای همدم مورد نظر (بیوگرافی همدم) را وارد کنید:", reply_markup=get_cancel_keyboard())
    await state.set_state(AdminState.waiting_for_add_user_desired_bio)

@router.message(AdminState.waiting_for_add_user_desired_bio)
async def process_add_user_desired_bio(message: Message, state: FSMContext):
    if message.text == "❌ انصراف":
        await message.answer("عملیات لغو شد.")
        await state.clear()
        return

    await state.update_data(add_user_desired_bio=message.text)
    
    from keyboards import get_relationship_type_keyboard
    await message.answer("💍 نوع رابطه مورد نظر:", reply_markup=get_relationship_type_keyboard())
    await state.set_state(AdminState.waiting_for_add_user_rel_type)

@router.message(AdminState.waiting_for_add_user_rel_type)
async def process_add_user_rel_type(message: Message, state: FSMContext):
    if message.text == "❌ انصراف":
        await message.answer("عملیات لغو شد.")
        await state.clear()
        return
        
    # Mapping
    rel_map = {
        "💍 بلند مدت (ازدواج)": "Marriage",
        "🥂 کوتاه مدت (دوستی)": "Doosti"
    }
    
    rel_type = rel_map.get(message.text, "Doosti") # Default to Doosti if manual text
    
    data = await state.get_data()
    user_id = data.get('add_user_id')
    
    # Construct profile data
    profile_data = {
        'user_id': user_id,
        'name': data.get('add_user_name'),
        'age': data.get('add_user_age'),
        'age_pref_min': data.get('add_user_age_pref_min'),
        'age_pref_max': data.get('add_user_age_pref_max'),
        'location': data.get('add_user_location'),
        'bio': data.get('add_user_bio'),
        'desired_bio': data.get('add_user_desired_bio'),
        'relationship_type': rel_type,
        'photo_file_id': None # No photo for manual add
    }
    
    # Save to DB
    from db import save_profile, add_user_manual, update_profile_status
    
    try:
        # First ensure user exists in users table and update basic info
        gender = data.get('add_user_gender')
        name = profile_data['name']
        await add_user_manual(user_id, gender, name)
        
        # Save profile
        await save_profile(profile_data)
        
        # Set status to locked (active) immediately since admin added it
        await update_profile_status(user_id, 'locked')
        
        # Send to Gender Channel
        try:
            target_channel_id = config.male_channel_id if gender == 'male' else config.female_channel_id
            
            gender_str = "آقا" if gender == 'male' else "خانم"
            
            caption = (
                f"👤 **پروفایل جدید**\n\n"
                f"📛 نام: {profile_data['name']}\n"
                f"⚧ جنسیت: {gender_str}\n"
                f"🎂 سن: {profile_data['age']}\n"
                f"🏙 شهر: {profile_data['location']}\n"
                f"📝 درباره: {profile_data['bio']}\n"
                f"🆔 کد: {user_id}\n"
            )
            
            # No photo for manual add usually
            await message.bot.send_message(target_channel_id, caption)
            
        except Exception as e:
            print(f"Failed to send to channel: {e}")
        
        await message.answer(f"✅ کاربر {user_id} ({profile_data['name']}) با موفقیت ثبت شد.", reply_markup=get_admin_panel_keyboard())
        
    except Exception as e:
        await message.answer(f"❌ خطا در ثبت کاربر: {e}")
        
    await state.clear()

@router.message(Command("announce_men"))
async def cmd_announce_men(message: Message):
    if not await is_admin(message.from_user.id):
        return
    
    text = message.text.replace("/announce_men", "", 1).strip()
    if not text:
        await message.answer("لطفاً متن پیام را وارد کنید.")
        return
        
    users = await get_all_user_ids()
    count = 0
    await message.answer(f"⏳ در حال ارسال پیام به آقایان...")
    
    for user_id in users:
        user = await get_user(user_id)
        if user and user['gender'] == 'male':
            try:
                await message.bot.send_message(user_id, text)
                count += 1
                if count % 20 == 0: await asyncio.sleep(1)
            except: pass
            
    await message.answer(f"✅ پیام به {count} کاربر آقا ارسال شد.")

@router.message(Command("announce_women"))
async def cmd_announce_women(message: Message):
    if not await is_admin(message.from_user.id):
        return
    
    text = message.text.replace("/announce_women", "", 1).strip()
    if not text:
        await message.answer("لطفاً متن پیام را وارد کنید.")
        return
        
    users = await get_all_user_ids()
    count = 0
    await message.answer(f"⏳ در حال ارسال پیام به خانم‌ها...")
    
    for user_id in users:
        user = await get_user(user_id)
        if user and user['gender'] == 'female':
            try:
                await message.bot.send_message(user_id, text)
                count += 1
                if count % 20 == 0: await asyncio.sleep(1)
            except: pass
            
    await message.answer(f"✅ پیام به {count} کاربر خانم ارسال شد.")

# --- V2 Admin Features ---

@router.callback_query(F.data.startswith("approve_user_"))
async def approve_user_callback(callback: CallbackQuery):
    if not await is_admin(callback.from_user.id):
        await callback.answer("دسترسی ندارید.", show_alert=True)
        return

    user_id = int(callback.data.split("_")[2])
    
    # Update status to locked (Active)
    await update_profile_status(user_id, 'locked')
    
    # Log action
    await log_admin_action(callback.from_user.id, "approve_profile", user_id, "Profile approved via callback")
    
    # Send to Gender Channel
    try:
        user = await get_user(user_id)
        if user:
            target_channel_id = config.male_channel_id if user['gender'] == 'male' else config.female_channel_id
            
            # Construct caption
            name = user['name'] if user['name'] else user['full_name']
            age = user['age'] if user['age'] else "??"
            city = user['location'] if user['location'] else "نامشخص"
            bio = user['bio'] if user['bio'] else "..."
            gender_str = "آقا" if user['gender'] == 'male' else "خانم"
            
            caption = (
                f"👤 **پروفایل جدید**\n\n"
                f"📛 نام: {name}\n"
                f"⚧ جنسیت: {gender_str}\n"
                f"🎂 سن: {age}\n"
                f"🏙 شهر: {city}\n"
                f"📝 درباره: {bio}\n"
                f"🆔 کد: {user['user_id']}\n"
            )
            
            if user['photo_file_id']:
                await callback.bot.send_photo(target_channel_id, user['photo_file_id'], caption=caption)
            else:
                await callback.bot.send_message(target_channel_id, caption)
    except Exception as e:
        print(f"Failed to send to channel: {e}")
    
    # Notify user
    try:
        await callback.bot.send_message(
            user_id,
            "✅ پروفایل شما تایید شد!\nاکنون در لیست جستجو قرار گرفتید و به زودی همدم مناسب شما پیدا خواهد شد."
        )
    except Exception:
        pass
        
    await callback.answer("✅ کاربر تایید شد.")
    await callback.message.edit_caption(caption=f"{callback.message.caption}\n\n✅ تایید شده توسط {callback.from_user.full_name}")

@router.callback_query(F.data.startswith("reject_user_"))
async def reject_user_start(callback: CallbackQuery, state: FSMContext):
    if not await is_admin(callback.from_user.id):
        await callback.answer("دسترسی ندارید.", show_alert=True)
        return

    user_id = int(callback.data.split("_")[2])
    await state.update_data(reject_user_id=user_id)
    
    await callback.message.answer(
        "لطفاً دلیل رد پروفایل را وارد کنید:",
        reply_markup=get_cancel_keyboard()
    )
    await state.set_state(AdminState.waiting_for_rejection_reason)
    await callback.answer()

@router.message(AdminState.waiting_for_rejection_reason)
async def process_rejection_reason(message: Message, state: FSMContext):
    if message.text == "❌ انصراف":
        await message.answer("عملیات لغو شد.", reply_markup=get_admin_panel_keyboard())
        await state.clear()
        return

    data = await state.get_data()
    user_id = data.get('reject_user_id')
    reason = message.text
    
    if not user_id:
        await state.clear()
        return

    # Update status to temp (Rejected/Needs Edit) or specific rejected status?
    # Usually we revert to temp so they can edit. Or stay in pending?
    # Let's set to 'rejected' so they know.
    await update_profile_status(user_id, 'rejected')
    
    # Log action
    await log_admin_action(message.from_user.id, "reject_profile", user_id, f"Reason: {reason}")
    
    # Notify user
    try:
        await message.bot.send_message(
            user_id,
            f"❌ پروفایل شما رد شد.\nدلیل: {reason}\nلطفاً پروفایل خود را ویرایش کنید."
        )
    except Exception:
        pass
        
    await message.answer(f"✅ پروفایل کاربر {user_id} رد شد.")
    await state.clear()

@router.message(Command("shadow_ban"))
async def cmd_shadow_ban(message: Message):
    if not await is_owner(message.from_user.id):
        return
        
    args = message.text.split()
    if len(args) != 2:
        await message.answer("فرمت صحیح: /shadow_ban USER_ID")
        return
        
    try:
        user_id = int(args[1])
        # Toggle shadow ban? Or just set? Prompt says "Only Owner can apply/remove".
        # Let's check current status.
        is_banned = await is_shadow_banned(user_id)
        new_status = 1 if not is_banned else 0
        
        async with aiosqlite.connect("blind_date.db") as db:
            await db.execute("UPDATE users SET is_shadow_banned = ? WHERE user_id = ?", (new_status, user_id))
            await db.commit()
            
        status_text = "شدو بن شد" if new_status else "از شدو بن خارج شد"
        await message.answer(f"✅ کاربر {user_id} {status_text}.")
        
        await log_admin_action(message.from_user.id, "shadow_ban", user_id, f"Set to {new_status}")
        
    except ValueError:
        await message.answer("آیدی باید عدد باشد.")


