from aiogram import Router, F
from aiogram.types import Message, ReplyKeyboardRemove, ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.context import FSMContext
from keyboards import get_settings_keyboard, get_profile_edit_keyboard, get_main_menu_keyboard, get_cancel_keyboard, get_relationship_type_keyboard
from db import get_user, update_user_role, delete_user_full, get_profile, save_profile, update_profile_status
from states import EditProfile
import aiosqlite
import logging

logger = logging.getLogger(__name__)
router = Router()

@router.message(F.text == "⚙️ تنظیمات")
async def settings_menu(message: Message):
    await message.answer("⚙️ **منوی تنظیمات**\n\nلطفاً یکی از گزینه‌های زیر را انتخاب کنید:", reply_markup=get_settings_keyboard())

@router.message(F.text == "✏️ ویرایش پروفایل")
async def edit_profile_menu(message: Message):
    profile = await get_profile(message.from_user.id)
    if not profile:
        await message.answer("❌ شما هنوز پروفایلی ندارید. لطفا ابتدا ثبت نام کنید.")
        return
    await message.answer("✏️ **ویرایش پروفایل**\n\nکدام بخش را می‌خواهید تغییر دهید؟\n(توجه: تغییرات نیاز به تایید مجدد دارند)", reply_markup=get_profile_edit_keyboard())

@router.message(F.text == "🔙 بازگشت")
async def back_to_settings(message: Message, state: FSMContext):
    current_state = await state.get_state()
    if current_state in [s.state for s in EditProfile]:
        await state.clear()
        await message.answer("✏️ ویرایش لغو شد.", reply_markup=get_profile_edit_keyboard())
    else:
        # Check if we are in settings menu or main menu
        # If user clicked "Back" in Settings menu (which doesn't exist in my design, but "Back" button exists in Edit Menu)
        # My Edit Menu has "Back".
        await message.answer("⚙️ منوی تنظیمات:", reply_markup=get_settings_keyboard())

@router.message(F.text == "🏠 بازگشت به منوی اصلی")
async def back_to_main_menu_settings(message: Message):
    await message.answer("🏠 منوی اصلی:", reply_markup=get_main_menu_keyboard())

# --- Edit Handlers ---

async def update_profile_field(user_id: int, field: str, value):
    profile = await get_profile(user_id)
    if not profile:
        return False
    
    data = dict(profile)
    data[field] = value
    # Ensure all required fields for save_profile are present
    # save_profile expects: user_id, name, age, age_pref_min, age_pref_max, location, bio, desired_bio, relationship_type, photo_file_id
    # profile row has these keys.
    
    await save_profile(data)
    # After save, status is 'temp'. We should probably set it to 'pending_review' as per V2 rules
    await update_profile_status(user_id, 'pending_review')
    return True

@router.message(F.text == "📝 بیوگرافی")
async def edit_bio_start(message: Message, state: FSMContext):
    await message.answer("لطفاً بیوگرافی جدید خود را وارد کنید:\n(توضیحی درباره خودتان، علایق و...)", reply_markup=get_cancel_keyboard())
    await state.set_state(EditProfile.waiting_for_bio)

@router.message(EditProfile.waiting_for_bio)
async def edit_bio_save(message: Message, state: FSMContext):
    if message.text == "❌ انصراف":
        await state.clear()
        await message.answer("تغییر بیوگرافی لغو شد.", reply_markup=get_profile_edit_keyboard())
        return

    new_bio = message.text
    if len(new_bio) < 10:
        await message.answer("بیوگرافی باید حداقل ۱۰ کاراکتر باشد.")
        return
        
    await update_profile_field(message.from_user.id, 'bio', new_bio)
    await state.clear()
    await message.answer("✅ بیوگرافی شما بروز شد و برای تایید ارسال گردید.", reply_markup=get_profile_edit_keyboard())

@router.message(F.text == "🏙 شهر")
async def edit_location_start(message: Message, state: FSMContext):
    await message.answer("لطفاً نام شهر جدید خود را وارد کنید:", reply_markup=get_cancel_keyboard())
    await state.set_state(EditProfile.waiting_for_location)

@router.message(EditProfile.waiting_for_location)
async def edit_location_save(message: Message, state: FSMContext):
    if message.text == "❌ انصراف":
        await state.clear()
        await message.answer("تغییر شهر لغو شد.", reply_markup=get_profile_edit_keyboard())
        return

    await update_profile_field(message.from_user.id, 'location', message.text)
    await state.clear()
    await message.answer("✅ شهر شما بروز شد.", reply_markup=get_profile_edit_keyboard())

@router.message(F.text == "🎂 سن")
async def edit_age_start(message: Message, state: FSMContext):
    await message.answer("لطفاً سن جدید خود را وارد کنید (عدد):", reply_markup=get_cancel_keyboard())
    await state.set_state(EditProfile.waiting_for_age)

@router.message(EditProfile.waiting_for_age)
async def edit_age_save(message: Message, state: FSMContext):
    if message.text == "❌ انصراف":
        await state.clear()
        await message.answer("تغییر سن لغو شد.", reply_markup=get_profile_edit_keyboard())
        return

    if not message.text.isdigit():
        await message.answer("لطفاً فقط عدد وارد کنید.")
        return
        
    age = int(message.text)
    if not (18 <= age <= 99):
        await message.answer("سن باید بین ۱۸ تا ۹۹ باشد.")
        return

    await update_profile_field(message.from_user.id, 'age', age)
    await state.clear()
    await message.answer("✅ سن شما بروز شد.", reply_markup=get_profile_edit_keyboard())

@router.message(F.text == "💞 نوع رابطه")
async def edit_rel_start(message: Message, state: FSMContext):
    await message.answer("لطفاً نوع رابطه مدنظر خود را انتخاب کنید:", reply_markup=get_relationship_type_keyboard())
    await state.set_state(EditProfile.waiting_for_relationship_type)

@router.message(EditProfile.waiting_for_relationship_type)
async def edit_rel_save(message: Message, state: FSMContext):
    if message.text == "❌ انصراف":
        await state.clear()
        await message.answer("تغییر نوع رابطه لغو شد.", reply_markup=get_profile_edit_keyboard())
        return
        
    valid_types = ["💍 بلند مدت (ازدواج)", "🥂 کوتاه مدت (دوستی)"] 
    if message.text not in valid_types:
        await message.answer("لطفاً یکی از گزینه‌های موجود را انتخاب کنید.")
        return
    
    # Store clean value in DB or display value? 
    # Usually better to store a key, but for simplicity let's store the text or map it.
    # The registration handler likely stores the text.
    
    await update_profile_field(message.from_user.id, 'relationship_type', message.text)
    await state.clear()
    await message.answer("✅ نوع رابطه بروز شد.", reply_markup=get_profile_edit_keyboard())

@router.message(F.text == "🖼 عکس پروفایل")
async def edit_photo_start(message: Message, state: FSMContext):
    await message.answer("لطفاً عکس جدید خود را ارسال کنید:", reply_markup=get_cancel_keyboard())
    await state.set_state(EditProfile.waiting_for_photo)

@router.message(EditProfile.waiting_for_photo, F.photo)
async def edit_photo_save(message: Message, state: FSMContext):
    photo_id = message.photo[-1].file_id
    await update_profile_field(message.from_user.id, 'photo_file_id', photo_id)
    await state.clear()
    await message.answer("✅ عکس پروفایل شما بروز شد.", reply_markup=get_profile_edit_keyboard())

@router.message(EditProfile.waiting_for_photo)
async def edit_photo_invalid(message: Message, state: FSMContext):
    if message.text == "❌ انصراف":
        await state.clear()
        await message.answer("تغییر عکس لغو شد.", reply_markup=get_profile_edit_keyboard())
        return
    await message.answer("لطفاً یک عکس ارسال کنید.")

# --- Account Actions ---

@router.message(F.text == "⏸ توقف موقت")
async def pause_account(message: Message):
    async with aiosqlite.connect("blind_date.db") as db:
        # Check current status
        async with db.execute("SELECT is_paused FROM users WHERE user_id = ?", (message.from_user.id,)) as cursor:
            row = await cursor.fetchone()
            is_paused = row[0] if row else 0
            
        new_status = 1 if not is_paused else 0
        await db.execute("UPDATE users SET is_paused = ? WHERE user_id = ?", (new_status, message.from_user.id))
        await db.commit()
    
    status_text = "غیرفعال" if new_status else "فعال"
    msg = f"⏸ حساب شما {status_text} شد."
    if new_status:
        msg += "\nدیگر در جستجوها نمایش داده نمی‌شوید."
    else:
        msg += "\nمجدداً در جستجوها نمایش داده می‌شوید."
        
    await message.answer(msg, reply_markup=get_settings_keyboard())

@router.message(F.text == "🗑 حذف حساب کاربری")
async def delete_account_confirm(message: Message):
    confirm_kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="⚠️ بله، حذف شود")],
            [KeyboardButton(text="❌ انصراف")]
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )
    await message.answer(
        "⚠️ **هشدار جدی** ⚠️\n\n"
        "آیا مطمئن هستید که می‌خواهید حساب کاربری خود را حذف کنید؟\n"
        "این عمل غیرقابل بازگشت است و تمام اطلاعات، پیام‌ها و مچ‌های شما پاک خواهد شد.",
        reply_markup=confirm_kb
    )

@router.message(F.text == "⚠️ بله، حذف شود")
async def delete_account_execute(message: Message, state: FSMContext):
    await delete_user_full(message.from_user.id)
    await state.clear()
    await message.answer("🗑 حساب کاربری شما با موفقیت حذف شد.\nامیدواریم دوباره شما را ببینیم.", reply_markup=ReplyKeyboardRemove())
