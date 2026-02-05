import asyncio
import os
from config import config
from aiogram import Bot
from aiogram.client.session.aiohttp import AiohttpSession

async def set_webhook(url=None):
    webhook_url = url
    if not webhook_url:
        webhook_url = input("Enter your webhook URL (e.g., https://your-app.pythonanywhere.com/webhook): ").strip()
    
    if not webhook_url:
        print("Webhook URL cannot be empty.")
        return

    if not config.bot_token:
        print("Error: BOT_TOKEN not found in .env")
        return

    # Check for PythonAnywhere proxy
    session = None
    if 'PYTHONANYWHERE_DOMAIN' in os.environ:
        print("DEBUG: Detected PythonAnywhere environment. Configuring proxy.")
        session = AiohttpSession(proxy="http://proxy.server:3128")

    bot = Bot(token=config.bot_token, session=session)
    
    try:
        print(f"Setting webhook to: {webhook_url}")
        await bot.set_webhook(webhook_url)
        print("✅ Webhook set successfully!")
        
        info = await bot.get_webhook_info()
        print(f"Current Webhook Info: {info}")
        
    except Exception as e:
        print(f"❌ Error setting webhook: {e}")
    finally:
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(set_webhook())
