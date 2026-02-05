from aiogram import Bot
from aiogram.types import BotCommand, BotCommandScopeChat, BotCommandScopeDefault

# Define Command Lists
USER_COMMANDS = [
    BotCommand(command="start", description="شروع مجدد / منوی اصلی"),
    BotCommand(command="myrole", description="مشاهده وضعیت و نقش من"),
    BotCommand(command="pause", description="توقف موقت جستجو"),
    BotCommand(command="resume", description="فعال‌سازی مجدد جستجو"),
    BotCommand(command="support", description="تماس با پشتیبانی"),
    BotCommand(command="cancel", description="انصراف از عملیات فعلی"),
    BotCommand(command="help", description="راهنما"),
]

ADMIN_COMMANDS = USER_COMMANDS + [
    BotCommand(command="admin_panel", description="👮 پنل ادمین"),
    BotCommand(command="stats", description="📊 آمار ربات"),
    BotCommand(command="user_info", description="اطلاعات کاربر (user_info ID)"),
    BotCommand(command="ban", description="مسدود کردن (ban ID)"),
    BotCommand(command="unban", description="رفع مسدودیت (unban ID)"),
    BotCommand(command="add_user", description="افزودن کاربر دستی"),
    BotCommand(command="dm", description="ارسال پیام مستقیم به کاربر"),
    BotCommand(command="announcement", description="ارسال پیام همگانی"),
]

OWNER_COMMANDS = ADMIN_COMMANDS + [
    BotCommand(command="owner_panel", description="👑 پنل مدیریت"),
    BotCommand(command="add_admin", description="افزودن ادمین"),
    BotCommand(command="remove_admin", description="حذف ادمین"),
    BotCommand(command="force_match", description="اجرای دستی سیستم مچینگ"),
    BotCommand(command="shadow_ban", description="شدو بن کاربر"),
]

async def setup_bot_commands(bot: Bot):
    """
    Sets the default commands for the bot (User role).
    This should be called on bot startup.
    """
    try:
        await bot.set_my_commands(USER_COMMANDS, scope=BotCommandScopeDefault())
        print("✅ Default bot commands set successfully.")
    except Exception as e:
        print(f"❌ Failed to set default bot commands: {e}")

async def set_user_specific_commands(bot: Bot, user_id: int, role: str):
    """
    Sets commands for a specific user based on their role.
    """
    role = role.lower().strip()
    commands = USER_COMMANDS
    
    if role == 'creator' or role == 'owner':
        commands = OWNER_COMMANDS
    elif role == 'admin':
        commands = ADMIN_COMMANDS
        
    try:
        await bot.set_my_commands(commands, scope=BotCommandScopeChat(chat_id=user_id))
        # print(f"DEBUG: Commands set for user {user_id} (Role: {role})")
    except Exception as e:
        print(f"❌ Failed to set commands for user {user_id}: {e}")
