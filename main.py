import asyncio
import logging
import sys
import os
from aiogram import Bot, Dispatcher
from aiogram.client.session.aiohttp import AiohttpSession
from config import config
import common, registration, admin, settings
from check_ban import BanCheckMiddleware
from db import init_db
from matching_engine import run_matching_engine
from tasks import scheduler
from commands import setup_bot_commands

# Configure logging
logging.basicConfig(level=logging.INFO, stream=sys.stdout)
logger = logging.getLogger(__name__)

async def periodic_matching(bot: Bot):
    while True:
        await asyncio.sleep(60 * 60) # Run every hour (or faster for testing)
        try:
            await run_matching_engine(bot)
        except Exception as e:
            logger.error(f"Error in matching cycle: {e}")

async def init_app():
    """Initialize bot, dispatcher, and database without starting polling."""
    print(f"DEBUG: Config token present: {bool(config.bot_token)}")
    if not config.bot_token:
        print("❌ ERROR: BOT_TOKEN is not set in .env file!")
        logger.error("BOT_TOKEN is not set in .env file!")
        return None, None

    # Initialize Database
    try:
        await init_db()
        print("✅ Database initialized.")
    except Exception as e:
        print(f"❌ Database error: {e}")
        return None, None
    
    # Check for PythonAnywhere proxy
    session = None
    if 'PYTHONANYWHERE_DOMAIN' in os.environ:
        print("DEBUG: Detected PythonAnywhere environment. Configuring proxy.")
        session = AiohttpSession(proxy="http://proxy.server:3128")
    
    bot = Bot(token=config.bot_token, session=session)
    
    dp = Dispatcher()
    
    # Middlewares
    dp.message.middleware(BanCheckMiddleware())
    
    # Routers
    dp.include_router(settings.router) # Priority to settings to catch "Back" buttons if needed
    dp.include_router(common.router)
    dp.include_router(registration.router)
    dp.include_router(admin.router)

    return bot, dp

async def main():
    print("DEBUG: Entering main function")
    print("Starting bot...")
    
    bot, dp = await init_app()
    if not bot or not dp:
        return

    # Setup Default Commands
    await setup_bot_commands(bot)
    
    # Background Tasks
    asyncio.create_task(scheduler(bot))
    asyncio.create_task(periodic_matching(bot))
    
    print("✅ Bot started! Press Ctrl+C to stop.")
    logger.info("Bot started!")
    
    # Ensure webhook is removed before polling to avoid conflicts
    await bot.delete_webhook(drop_pending_updates=True)
    
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        print("Bot stopped!")
        logger.info("Bot stopped!")
