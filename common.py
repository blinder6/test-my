import logging
import aiosqlite
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, ReplyKeyboardRemove, CallbackQuery
from aiogram.fsm.context import FSMContext
from states import Registration, SearchState, MatchState, ReportState
from config import Config, config
from keyboards import get_consent_keyboard, get_main_menu_keyboard, get_profile_action_keyboard, get_saved_profile_action_keyboard, get_saved_profile_view_keyboard, get_pagination_keyboard, get_report_reason_keyboard
from db import get_user, get_user_for_search, add_saved_profile, remove_saved_profile, get_saved_profiles, add_user, update_user_role, get_users_paginated, count_users, get_match, update_match_status, add_to_match_history, add_report, update_trust_score, log_admin_action, get_privileged_users
from helpers import is_creator, is_owner, is_admin
from commands import set_user_specific_commands
import asyncio

router = Router()

async def get_user_role(user_id: int) -> str:
    if await is_creator(user_id):
        return "creator"
    if await is_owner(user_id):
        return "owner"
    if await is_admin(user_id):
        return "admin"
    return "user"

@router.message(Command("myrole"))
async def cmd_myrole(message: Message):
    user_id = message.from_user.id
    config = Config()
    
    is_adm = await is_admin(user_id)
    is_own = await is_owner(user_id)
    is_crt = await is_creator(user_id)
    
    role = await get_user_role(user_id)
    
    info = (
        f"🆔 User ID: `{user_id}`\n"
        f"👮 Is Admin: {is_adm}\n"
        f"👑 Is Owner: {is_own}\n"
        f"🛠 Is Creator: {is_crt}\n"
        f"🏷 Resolved Role: `{role}`\n"
        f"📜 Config Admin IDs: `{config.admin_ids}`"
    )
    await message.answer(info, parse_mode="Markdown")

@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    
    user_id = message.from_user.id
    config = Config()
    
    # Determine privileged role from config
    privileged_role = None
    if user_id == config.creator_id:
        privileged_role = "creator"
    elif user_id in config.owner_ids:
        privileged_role = "owner"
    elif user_id in config.admin_ids:
        privileged_role = "admin"

    # Log debug info
    print(f"DEBUG: User {user_id} start. Config Admin IDs: {config.admin_ids}. Privileged Role: {privileged_role}")

    # Check if user already exists
    user = await get_user(user_id)

    if privileged_role:
        # User is privileged
        if user:
            # User exists, check if role needs update
            current_role = user['role']
            # We should respect hierarchy: creator > owner > admin > user
            # If config says creator, force creator.
            # If config says owner, force owner (unless they are creator in DB? No, config is source of truth).
            if current_role != privileged_role:
                await update_user_role(user_id, privileged_role)
            
            await set_user_specific_commands(message.bot, user_id, privileged_role)
            
            await message.answer(
                f"سلام {user['full_name']} عزیز! 👋\nشما به عنوان {privileged_role} شناخته شدید.",
                reply_markup=get_main_menu_keyboard(privileged_role)
            )
            return
        else:
            # User does not exist, auto-register
            username = message.from_user.username or ""
            full_name = message.from_user.full_name or "Admin"
            # Default gender to male for admins, they can edit profile later if they want to participate
            await add_user(user_id, username, full_name, "", "male")
            await update_user_role(user_id, privileged_role)
            
            await set_user_specific_commands(message.bot, user_id, privileged_role)

            await message.answer(
                f"سلام {full_name}! 👋\nشما به عنوان {privileged_role} ثبت شدید.",
                reply_markup=get_main_menu_keyboard(privileged_role)
            )
            return
    
    if user:
        role = await get_user_role(message.from_user.id)
        await set_user_specific_commands(message.bot, message.from_user.id, role)
        await message.answer(
            f"سلام {user['full_name']} عزیز! 👋\nبه ربات بلایند دیت خوش برگشتید.",
            reply_markup=get_main_menu_keyboard(role)
        )
        return

    welcome_text = (
        "🌹 به ربات همسریابی و دوستیابی «بلایند دیت» خوش آمدید 🌹\n\n"
        "اینجا جایی است که عشق و احساس، در محیطی امن و محرمانه شکل می‌گیرد.\n"
        "ما به حریم خصوصی شما احترام می‌گذاریم و هویت شما تا زمان پیدا شدن یک همدم واقعی، مخفی می‌ماند.\n\n"
        "📜 **قوانین و شرایط استفاده (V2)**:\n"
        "۱. **حریم خصوصی**: اطلاعات شما محفوظ است و فقط پس از تایید دوطرفه نمایش داده می‌شود.\n"
        "۲. **روند پرداخت**: پس از پیدا شدن همدم، برای دریافت اطلاعات تماس باید حق اشتراک پرداخت کنید.\n"
        "۳. **رفتار**: هرگونه مزاحمت، توهین یا ارسال اطلاعات جعلی منجر به مسدود شدن دائمی می‌شود.\n"
        "۴. **امنیت**: اسکرین‌شات گرفتن از پروفایل‌ها ممنوع است (در صورت امکان).\n"
        "۵. **سن قانونی**: استفاده از این ربات برای افراد زیر ۱۸ سال ممنوع است.\n\n"
        "با زدن دکمه زیر، تایید می‌کنید که تمام قوانین را مطالعه کرده و می‌پذیرید."
    )
    await message.answer(welcome_text, reply_markup=get_consent_keyboard())
    await state.set_state(Registration.waiting_for_consent)

@router.message(Command("cancel"))
@router.message(F.text == "❌ انصراف")
async def cmd_cancel(message: Message, state: FSMContext):
    await state.clear()
    user = await get_user(message.from_user.id)
    if user:
        role = await get_user_role(message.from_user.id)
        await message.answer("عملیات لغو شد. بازگشت به منوی اصلی.", reply_markup=get_main_menu_keyboard(role))
    else:
        await message.answer("عملیات لغو شد. هر زمان مایل بودید، دوباره با /start شروع کنید.", reply_markup=ReplyKeyboardRemove())

@router.message(F.text == "🔙 بازگشت به منوی اصلی")
async def back_to_main_menu(message: Message, state: FSMContext):
    await state.clear()
    user = await get_user(message.from_user.id)
    if user:
        role = await get_user_role(message.from_user.id)
        await message.answer("منوی اصلی:", reply_markup=get_main_menu_keyboard(role))
    else:
        await message.answer("لطفا ابتدا ثبت نام کنید: /start")

@router.message(F.text == "👤 پروفایل من")
async def show_profile(message: Message):
    user = await get_user_for_search(message.from_user.id)
    if not user:
        await message.answer("شما هنوز ثبت نام نکرده‌اید.")
        return
    
    age = user['age'] if user['age'] else "نامشخص"
    city = user['location'] if user['location'] else "نامشخص"
    rel_type = user['relationship_type'] if user['relationship_type'] else "نامشخص"
    bio = user['bio'] if user['bio'] else "..."
    
    # Determine status
    if user['status'] is None:
        status_text = "بدون پروفایل دیت"
    elif user['status'] == 'locked':
        status_text = "قفل شده (در حال نمایش)"
    else:
        status_text = "فعال"

    profile_text = (
        f"👤 **پروفایل شما**:\n\n"
        f"📛 نام: {user['full_name']}\n"
        f"🎂 سن: {age}\n"
        f"👫 جنسیت: {'آقا' if user['gender'] == 'male' else 'خانم'}\n"
        f"🏙 شهر: {city}\n"
        f"💍 نوع رابطه: {rel_type}\n"
        f"📝 درباره من: {bio}\n\n"
        f"✨ وضعیت پروفایل: {status_text}"
    )
    await message.answer(profile_text)

@router.message(F.text == "📞 پشتیبانی")
async def cmd_support(message: Message):
    contact = config.required_contact_id if config.required_contact_id else "ادمین"
    
    text = (
        "📞 **پشتیبانی و ارتباط با ما**\n\n"
        f"برای هرگونه سوال، مشکل یا تایید پرداخت، لطفاً با {contact} در ارتباط باشید.\n\n"
        "📢 کانال رسمی ما:\n"
        "https://t.me/Fotfooti\n"
    )
        
    await message.answer(text)

@router.message(F.text == "👥 مشاهده پروفایل‌ها")
async def browse_profiles_start(message: Message):
    user = await get_user(message.from_user.id)
    if not user:
        await message.answer("لطفا ابتدا ثبت نام کنید.")
        return

    # Determine opposite gender
    target_gender = 'female' if user['gender'] == 'male' else 'male'
    
    # Check if any users exist
    total_users = await count_users(target_gender)
    if total_users == 0:
        await message.answer("هیچ کاربری با این مشخصات یافت نشد.")
        return

    # Show first page (1 user per page for browsing mode?)
    # Or list mode? "browse profiles" usually implies cards.
    # Let's do 1 profile per page (card style).
    
    await show_browse_page(message, target_gender, 1, total_users)

async def show_browse_page(message: Message, gender: str, page: int, total_pages: int):
    offset = page - 1
    limit = 1
    users = await get_users_paginated(offset, limit, gender)
    
    if not users:
        await message.answer("کاربری یافت نشد.")
        return
        
    user = users[0]
    
    name = user['name'] if user['name'] else "ناشناس"
    age = user['age'] if user['age'] else "??"
    city = user['location'] if user['location'] else "نامشخص"
    bio = user['bio'] if user['bio'] else "..."
    
    caption = (
        f"👤 **مشخصات کاربر** ({page}/{total_pages})\n\n"
        f"📛 نام: {name}\n"
        f"🎂 سن: {age}\n"
        f"🏙 شهر: {city}\n"
        f"📝 درباره: {bio}\n"
    )
    
    keyboard = get_pagination_keyboard(page, total_pages, f"browse_{gender}")
    
    if user['photo_file_id']:
        await message.answer_photo(user['photo_file_id'], caption=caption, reply_markup=keyboard)
    else:
        await message.answer(caption, reply_markup=keyboard)

@router.callback_query(F.data.startswith("browse_"))
async def browse_pagination_callback(callback: CallbackQuery):
    try:
        data = callback.data.split("_")
        # format: browse_{gender}_page_{page}
        gender = data[1]
        page = int(data[3])
        
        total_users = await count_users(gender)
        
        # Delete previous message to avoid clutter or edit?
        # Editing photo is tricky if next user has no photo or vice versa.
        # Safest is delete and send new.
        await callback.message.delete()
        
        await show_browse_page(callback.message, gender, page, total_users)
    except Exception as e:
        await callback.answer("خطا در بارگذاری.")
        # print(e)

@router.message(F.text == "💞 شروع همسریابی")
async def start_matching_flow(message: Message):
    user = await get_user(message.from_user.id)
    if not user:
        await message.answer("لطفا ابتدا ثبت نام کنید.")
        return
        
    await message.answer("💞 سیستم هوشمند در حال جستجوی بهترین همدم برای شماست...\n\nلطفاً صبور باشید، به محض پیدا شدن گزینه مناسب به شما اطلاع خواهیم داد.")
    # Here we could trigger an immediate check if we wanted, but the periodic task handles it.

# --- New Features Implementation ---

@router.message(F.text == "🔍 جستجو با کد")
async def search_by_id_prompt(message: Message, state: FSMContext):
    await message.answer("لطفاً کد کاربری (ID) مورد نظر را وارد کنید:")
    await state.set_state(SearchState.waiting_for_search_id)

@router.message(SearchState.waiting_for_search_id)
async def process_search_id(message: Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("لطفاً فقط عدد وارد کنید.")
        return
    
    target_id = int(message.text)
    user = await get_user(message.from_user.id)
    
    if not user:
         await message.answer("لطفا ابتدا ثبت نام کنید.")
         await state.clear()
         return

    # Role check for special search
    is_privileged = await is_admin(user['user_id']) or await is_owner(user['user_id']) or await is_creator(user['user_id'])
    
    target_gender = None
    if not is_privileged:
        # Regular users can only see opposite gender
        target_gender = 'female' if user['gender'] == 'male' else 'male'
        
    target_profile = await get_user_for_search(target_id, target_gender)
    
    if not target_profile:
        await message.answer("کاربری با این مشخصات یافت نشد (یا جنسیت نامعتبر است).")
        await state.clear()
        return
        
    # Show Profile
    profile_text = (
        f"👤 **مشخصات کاربر {target_id}**:\n\n"
        f"📛 نام: {target_profile['name'] if target_profile['name'] else 'ناشناس'}\n"
        f"🎂 سن: {target_profile['age']}\n"
        f"🏙 شهر: {target_profile['location']}\n"
        f"📝 درباره: {target_profile['bio']}\n"
    )
    
    msg = await message.answer(
        profile_text, 
        reply_markup=get_profile_action_keyboard(target_id)
    )
    
    await state.clear()
    
    # Auto-delete after 30 seconds
    await asyncio.sleep(30)
    try:
        await msg.delete()
        await message.answer("⏳ زمان مشاهده پروفایل به پایان رسید.")
    except Exception:
        pass # Message might be already deleted

@router.callback_query(F.data.startswith("save_"))
async def save_user_callback(callback: CallbackQuery):
    target_id = int(callback.data.split("_")[1])
    await add_saved_profile(callback.from_user.id, target_id)
    await callback.answer("✅ کاربر در لیست ذخیره‌ها قرار گرفت.")

@router.callback_query(F.data.startswith("unsave_"))
async def unsave_user_callback(callback: CallbackQuery):
    target_id = int(callback.data.split("_")[1])
    await remove_saved_profile(callback.from_user.id, target_id)
    await callback.answer("✅ کاربر از لیست حذف شد.")
    # Refresh list? Ideally yes, but tricky in chat flow.
    await callback.message.delete()

@router.callback_query(F.data == "delete_msg")
async def delete_msg_callback(callback: CallbackQuery):
    await callback.message.delete()

@router.callback_query(F.data.startswith("view_"))
async def view_saved_callback(callback: CallbackQuery):
    target_id = int(callback.data.split("_")[1])
    # Logic similar to search but no gender check needed as it's already saved? 
    # Or keep strict? Let's keep it lenient since it's in saved list.
    target_profile = await get_user_for_search(target_id) 
    
    if not target_profile:
        await callback.answer("کاربر یافت نشد.")
        return

    profile_text = (
        f"👤 **مشخصات کاربر {target_id}**:\n\n"
        f"📛 نام: {target_profile['name']}\n"
        f"🎂 سن: {target_profile['age']}\n"
        f"🏙 شهر: {target_profile['location']}\n"
        f"📝 درباره: {target_profile['bio']}\n"
    )
    
    msg = await callback.message.answer(
        profile_text, 
        reply_markup=get_saved_profile_view_keyboard(target_id)
    )
    
    await callback.answer()
    
    # Auto-delete logic repeated
    await asyncio.sleep(30)
    try:
        await msg.delete()
        await callback.message.answer("⏳ زمان مشاهده پروفایل به پایان رسید.")
    except Exception:
        pass

@router.message(F.text == "⭐ لیست علاقه‌مندی‌ها")
async def show_saved_list(message: Message):
    # Show all matches that user saved (not just search results)
    saved_users = await get_saved_profiles(message.from_user.id)
    
    if not saved_users:
        await message.answer("⭐ لیست علاقه‌مندی‌های شما خالی است.")
        return
        
    await message.answer(f"⭐ **لیست علاقه‌مندی‌های شما ({len(saved_users)} نفر)**:")
    
    for user in saved_users:
        # Display name and age, fallback to defaults if missing
        name = user['name'] if user['name'] else user['full_name']
        age = user['age'] if user['age'] else "نامشخص"
        info = f"{name} ({age} ساله)"
        
        await message.answer(
            f"👤 {info}",
            reply_markup=get_saved_profile_action_keyboard(user['user_id'])
        )

@router.message(F.text == "📚 راهنما")
async def show_help(message: Message):
    help_text = (
        "📚 **راهنمای استفاده از ربات**\n\n"
        "1️⃣ **تکمیل پروفایل**: برای شروع، پروفایل خود را کامل کنید.\n"
        "2️⃣ **شروع همسریابی**: سیستم به صورت هوشمند شما را با افراد مناسب مچ می‌کند.\n"
        "3️⃣ **تایید دوطرفه**: اگر هر دو طرف مایل باشند، پروفایل کامل نمایش داده می‌شود.\n"
        "4️⃣ **امنیت**: اطلاعات شما کاملاً محرمانه است."
    )
    await message.answer(help_text)

@router.message(F.text == "💌 پیام‌های من")
async def show_my_messages(message: Message):
    # Currently just a placeholder or could show active matches
    match = await get_match(message.from_user.id) # This function gets match by ID, not user ID. Need get_active_match
    # We have get_active_match in db.py
    from db import get_active_match
    
    active_match = await get_active_match(message.from_user.id)
    if active_match:
        await message.answer("💌 شما یک گفتگوی فعال دارید!")
    else:
        await message.answer("💌 صندوق پیام شما خالی است.\nهنوز هیچ مچ فعالی ندارید.")

# --- V2 Features Handlers ---

@router.message(Command("pause"))
async def cmd_pause(message: Message):
    # Set is_paused = 1
    async with aiosqlite.connect("blind_date.db") as db:
        await db.execute("UPDATE users SET is_paused = 1 WHERE user_id = ?", (message.from_user.id,))
        await db.commit()
    await message.answer("⏸ وضعیت شما به «توقف» تغییر کرد. دیگر در جستجوها نمایش داده نمی‌شوید.")

@router.message(Command("resume"))
async def cmd_resume(message: Message):
    # Set is_paused = 0
    async with aiosqlite.connect("blind_date.db") as db:
        await db.execute("UPDATE users SET is_paused = 0 WHERE user_id = ?", (message.from_user.id,))
        await db.commit()
    await message.answer("▶️ وضعیت شما به «فعال» تغییر کرد. دوباره در جستجوها قرار گرفتید.")

@router.callback_query(F.data.startswith("match_accept_"))
async def match_accept_callback(callback: CallbackQuery):
    match_id = int(callback.data.split("_")[2])
    match = await get_match(match_id)
    
    if not match:
        await callback.answer("تطابق یافت نشد یا منقضی شده است.")
        return

    user_id = callback.from_user.id
    current_status = match['status']
    
    if current_status in ['rejected', 'cancelled', 'expired']:
        await callback.answer("این تطابق دیگر معتبر نیست.")
        return
        
    if current_status == 'confirmed': # Using 'confirmed' for final state, or 'accepted'? V2 says "ACCEPTED" then mutual view.
        # If already accepted by both
        await callback.answer("قبلاً تایید شده است.")
        return

    # Logic for mutual accept
    new_status = current_status
    other_user_id = match['female_id'] if match['male_id'] == user_id else match['male_id']
    
    if current_status == 'pending':
        if user_id == match['male_id']:
            new_status = 'accepted_male'
        else:
            new_status = 'accepted_female'
            
        await update_match_status(match_id, new_status)
        await callback.answer("✅ شما پذیرفتید. منتظر پاسخ طرف مقابل باشید.")
        await callback.message.edit_text(callback.message.text + "\n\n✅ شما پذیرفتید.")
        
    elif (current_status == 'accepted_male' and user_id == match['female_id']) or \
         (current_status == 'accepted_female' and user_id == match['male_id']):
        # Both accepted!
        new_status = 'accepted' # or 'confirmed'
        await update_match_status(match_id, new_status)
        await callback.answer("🎉 تبریک! طرف مقابل هم پذیرفت.")
        
        # Show profiles mutually
        # Need to fetch profiles
        user_profile = await get_user_for_search(user_id)
        other_profile = await get_user_for_search(other_user_id)
        
        # Function to send ephemeral profile
        async def send_ephemeral_profile(target_id, profile):
            # Send profile
            caption = (
                f"🎉 **تطابق موفق!**\n\n"
                f"نام: {profile['name']}\n"
                f"سن: {profile['age']}\n"
                f"شهر: {profile['location']}\n"
                f"بیو: {profile['bio']}\n\n"
                "⚠️ **هشدار امنیتی**:\n"
                "پیام تا ۳۰ ثانیه دیگر حذف می‌شود.\n"
                "اسکرین‌شات گرفتن ممنوع است."
            )
            
            try:
                if profile['photo_file_id']:
                    msg = await callback.bot.send_photo(
                        target_id, 
                        profile['photo_file_id'], 
                        caption=caption,
                        protect_content=True # Prevent forwarding and saving
                    )
                else:
                    msg = await callback.bot.send_message(
                        target_id, 
                        caption,
                        protect_content=True
                    )
                    
                # Schedule delete
                await asyncio.sleep(30)
                try:
                    await msg.delete()
                    await callback.bot.send_message(target_id, "⏳ زمان مشاهده تمام شد.")
                except: pass
            except Exception as e:
                print(f"Error sending ephemeral profile: {e}")

        # Send to both
        asyncio.create_task(send_ephemeral_profile(user_id, other_profile))
        asyncio.create_task(send_ephemeral_profile(other_user_id, user_profile))
        
        # Payment message with Smart Admin Selection
        admins = await get_privileged_users()
        admin_contact = "ادمین"
        if admins:
            # Smart Selection: Round Robin based on match_id
            idx = match_id % len(admins)
            selected_admin_id = admins[idx]
            admin_user = await get_user(selected_admin_id)
            if admin_user and admin_user['username']:
                admin_contact = f"@{admin_user['username']}"
            else:
                # Fallback to support command if no username
                admin_contact = "/support"
        
        payment_msg = (
            "💳 **مرحله بعدی: پرداخت و ورود به پیوی**\n\n"
            "برای دریافت آیدی طرف مقابل و چت خصوصی، لطفاً هزینه اشتراک را پرداخت کنید.\n"
            f"جهت پرداخت، به {admin_contact} پیام دهید.\n"
            f"کد تطابق شما: `{match_id}`"
        )
        await callback.bot.send_message(user_id, payment_msg)
        await callback.bot.send_message(other_user_id, payment_msg)
        
    else:
        await callback.answer("در انتظار...")

@router.callback_query(F.data.startswith("match_reject_"))
async def match_reject_callback(callback: CallbackQuery):
    match_id = int(callback.data.split("_")[2])
    match = await get_match(match_id)
    
    if not match:
        await callback.answer("تطابق یافت نشد.")
        return

    # Reject match
    await update_match_status(match_id, 'rejected')
    
    # Add to history
    await add_to_match_history(match['male_id'], match['female_id'], 'rejected')
    
    # Notify other user? "If either rejects: Match cancelled immediately... Users must NEVER be matched again"
    other_user_id = match['female_id'] if match['male_id'] == callback.from_user.id else match['male_id']
    
    await callback.answer("❌ رد شد.")
    await callback.message.edit_text("❌ شما این پیشنهاد را رد کردید.")
    
    try:
        await callback.bot.send_message(other_user_id, "❌ متاسفانه طرف مقابل پیشنهاد را رد کرد.")
    except: pass

@router.callback_query(F.data.startswith("match_report_"))
async def match_report_callback(callback: CallbackQuery, state: FSMContext):
    match_id = int(callback.data.split("_")[2])
    await state.update_data(report_match_id=match_id)
    
    await callback.message.answer(
        "🚨 دلیل گزارش خود را انتخاب کنید:",
        reply_markup=get_report_reason_keyboard()
    )
    await state.set_state(ReportState.waiting_for_report_reason)
    await callback.answer()

@router.callback_query(ReportState.waiting_for_report_reason)
async def process_report_reason(callback: CallbackQuery, state: FSMContext):
    reason = callback.data
    data = await state.get_data()
    match_id = data.get('report_match_id')
    
    match = await get_match(match_id)
    if not match:
        await callback.answer("خطا در یافتن تطابق.")
        await state.clear()
        return
        
    target_id = match['female_id'] if match['male_id'] == callback.from_user.id else match['male_id']
    
    # Add report
    await add_report(callback.from_user.id, target_id, reason)
    
    # Decrease trust score
    await update_trust_score(target_id, -10)
    
    await callback.message.edit_text("✅ گزارش شما ثبت شد و بررسی خواهد شد.")
    await state.clear()
    
    # Notify Owner
    # "Reports sent instantly to Owner"
    # We use config.owner_ids
    if config.owner_ids:
        report_msg = (
            "🚨 **گزارش تخلف جدید**\n\n"
            f"👤 گزارش‌دهنده: {callback.from_user.id}\n"
            f"🚫 متخلف: {target_id}\n"
            f"📝 دلیل: {reason}\n"
            f"🔗 کد تطابق: {match_id}"
        )
        for owner_id in config.owner_ids:
            try:
                await callback.bot.send_message(owner_id, report_msg)
            except: pass

@router.message(Command("report"))
async def cmd_report(message: Message, state: FSMContext):
    args = message.text.split()
    if len(args) != 2:
        await message.answer("فرمت صحیح: /report MATCH_ID")
        return
        
    match_id = args[1] # Actually validation needed
    # Reuse logic...
    await message.answer("این قابلیت فعلاً از طریق دکمه‌های گزارش در دسترس است.")

