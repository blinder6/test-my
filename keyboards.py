from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

def get_consent_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="✅ موافقم و ادامه می‌دهم")],
            [KeyboardButton(text="❌ انصراف")]
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )

def get_contact_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📞 ارسال شماره تماس", request_contact=True)]
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )

def get_relationship_type_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="💍 بلند مدت (ازدواج)")],
            [KeyboardButton(text="🥂 کوتاه مدت (دوستی)")]
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )

def get_confirmation_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="✅ ثبت نهایی")],
            [KeyboardButton(text="✏️ ویرایش")]
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )

def get_cancel_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="❌ انصراف")]
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )

def get_main_menu_keyboard(role: str = "user"):
    # Debug print
    print(f"DEBUG: Generating main menu for role: '{role}'")
    
    keyboard = [
        [KeyboardButton(text="💞 شروع همسریابی"), KeyboardButton(text="👤 پروفایل من")],
        [KeyboardButton(text="💌 پیام‌های من"), KeyboardButton(text="⭐ لیست علاقه‌مندی‌ها")],
        [KeyboardButton(text="⚙️ تنظیمات"), KeyboardButton(text="📞 پشتیبانی")],
        [KeyboardButton(text="📚 راهنما")]
    ]
    
    # Check if role is privileged. 
    # NOTE: role might be mixed case or have extra spaces, though DB usually keeps it clean.
    # We'll normalize just in case.
    normalized_role = role.lower().strip()
    
    if normalized_role in ["admin", "owner", "creator"]:
        keyboard.append([KeyboardButton(text="👮 پنل ادمین"), KeyboardButton(text="📢 ارسال همگانی")])
        keyboard.append([KeyboardButton(text="➕ کاربر موجود")])

    if normalized_role in ["owner", "creator"]:
        keyboard.append([KeyboardButton(text="👑 پنل مدیریت")])
        
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)

def get_settings_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="✏️ ویرایش پروفایل"), KeyboardButton(text="🖼 تغییر عکس")],
            [KeyboardButton(text="⏸ توقف موقت"), KeyboardButton(text="🗑 حذف حساب کاربری")],
            [KeyboardButton(text="🔙 بازگشت به منوی اصلی")]
        ],
        resize_keyboard=True
    )

def get_profile_edit_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="✏️ نام"), KeyboardButton(text="🎂 سن")],
            [KeyboardButton(text="🏙 شهر"), KeyboardButton(text="📝 بیوگرافی")],
            [KeyboardButton(text="💑 نوع رابطه"), KeyboardButton(text="🔙 بازگشت")]
        ],
        resize_keyboard=True
    )

def get_profile_action_keyboard(target_id: int):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="❤️ ذخیره در لیست", callback_data=f"save_{target_id}")],
            [InlineKeyboardButton(text="🗑 حذف پیام", callback_data="delete_msg")]
        ]
    )

def get_pagination_keyboard(current_page: int, total_pages: int, prefix: str, extra_data: str = ""):
    buttons = []
    if current_page > 1:
        buttons.append(InlineKeyboardButton(text="⬅️ قبلی", callback_data=f"{prefix}_page_{current_page - 1}{extra_data}"))
    
    buttons.append(InlineKeyboardButton(text=f"{current_page}/{total_pages}", callback_data="noop"))
    
    if current_page < total_pages:
        buttons.append(InlineKeyboardButton(text="بعدی ➡️", callback_data=f"{prefix}_page_{current_page + 1}{extra_data}"))
        
    return InlineKeyboardMarkup(inline_keyboard=[buttons, [InlineKeyboardButton(text="🗑 بستن لیست", callback_data="delete_msg")]])

def get_admin_user_action_keyboard(user_id: int):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="❌ حذف کاربر", callback_data=f"admin_del_{user_id}")],
            [InlineKeyboardButton(text="🔎 تطابق", callback_data=f"admin_match_{user_id}"), InlineKeyboardButton(text="✉️ پیام", callback_data=f"admin_dm_{user_id}")]
        ]
    )

def get_admin_broadcast_type_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📢 همه کاربران")],
            [KeyboardButton(text="👨 فقط آقایان"), KeyboardButton(text="👩 فقط خانم‌ها")],
            [KeyboardButton(text="❌ انصراف")]
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )

def get_saved_profile_action_keyboard(target_id: int):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💔 حذف از لیست", callback_data=f"unsave_{target_id}")],
            [InlineKeyboardButton(text="👁 مشاهده مجدد", callback_data=f"view_{target_id}")]
        ]
    )

def get_saved_profile_view_keyboard(target_id: int):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💔 حذف از لیست", callback_data=f"unsave_{target_id}")],
            [InlineKeyboardButton(text="🗑 حذف پیام", callback_data="delete_msg")]
        ]
    )

def get_admin_panel_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📊 آمار ربات"), KeyboardButton(text="📋 لیست کاربران")],
            [KeyboardButton(text="➕ کاربر موجود"), KeyboardButton(text="📢 ارسال همگانی")],
            [KeyboardButton(text="✅ رفع مسدودیت"), KeyboardButton(text="🔙 بازگشت به منوی اصلی")]
        ],
        resize_keyboard=True
    )

def get_owner_panel_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📢 ارسال همگانی"), KeyboardButton(text="➕ افزودن ادمین")],
            [KeyboardButton(text="➖ حذف ادمین"), KeyboardButton(text="👥 مدیریت کانال‌ها")],
            [KeyboardButton(text="➕ کاربر موجود"), KeyboardButton(text="📢 برادکست پروفایل‌ها")],
            [KeyboardButton(text="🔙 بازگشت به منوی اصلی")]
        ],
        resize_keyboard=True
    )

# --- V2 New Keyboards ---

def get_match_accept_keyboard(match_id: int):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ قبول می‌کنم", callback_data=f"match_accept_{match_id}"),
                InlineKeyboardButton(text="❌ رد می‌کنم", callback_data=f"match_reject_{match_id}")
            ],
            [InlineKeyboardButton(text="🚨 گزارش تخلف", callback_data=f"match_report_{match_id}")]
        ]
    )

def get_admin_approval_keyboard(user_id: int):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ تایید پروفایل", callback_data=f"approve_profile_{user_id}"),
                InlineKeyboardButton(text="❌ رد پروفایل", callback_data=f"reject_profile_{user_id}")
            ],
            [InlineKeyboardButton(text="👁 مشاهده کامل", callback_data=f"view_full_profile_{user_id}")]
        ]
    )

def get_report_reason_keyboard(target_id: int):
    reasons = [
        "پروفایل فیک / دروغین",
        "رفتار نامناسب / توهین",
        "کلاهبرداری / اسکم",
        "تبلیغات مزاحم",
        "سایر موارد"
    ]
    keyboard = []
    for reason in reasons:
        keyboard.append([InlineKeyboardButton(text=reason, callback_data=f"submit_report_{target_id}_{reason}")])
    
    keyboard.append([InlineKeyboardButton(text="❌ انصراف", callback_data="cancel_report")])
    
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def get_shadow_ban_keyboard(user_id: int):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="👻 شادوبن کردن", callback_data=f"shadow_ban_{user_id}")],
            [InlineKeyboardButton(text="✅ رفع شادوبن", callback_data=f"unshadow_ban_{user_id}")]
        ]
    )
