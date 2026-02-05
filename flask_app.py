from flask import Flask, request, jsonify
from aiogram import types, Dispatcher, Bot
from aiogram.types import Update
from main import init_app
import asyncio
from config import config
import os
import logging
import sys

# Configure logging
logging.basicConfig(level=logging.INFO, stream=sys.stdout)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Global variables for bot and dispatcher
bot: Bot = None
dp: Dispatcher = None
loop = asyncio.get_event_loop()

# Initialize bot and dispatcher synchronously for Flask
# Note: In a real production ASGI app, we'd use lifespan events.
# For WSGI (PythonAnywhere), we initialize once at module level or before first request.

async def setup():
    global bot, dp
    bot, dp = await init_app()
    if not bot or not dp:
        logger.error("Failed to initialize bot app")
    
    # Optional: Set webhook if not already set manually
    # await bot.set_webhook(config.webhook_url) 
    # But usually better to set it once via script to avoid startup delays/errors

# Run setup
try:
    loop.run_until_complete(setup())
except Exception as e:
    logger.error(f"Startup error: {e}")

@app.route('/')
def home():
    return "Bot is running!", 200

@app.route('/webhook', methods=['POST'])
def webhook_handler():
    """
    Handle incoming Telegram updates via webhook.
    """
    if not bot or not dp:
        return "Bot not initialized", 500
        
    try:
        # 1. Parse update from JSON
        data = request.json
        update = Update.model_validate(data, context={"bot": bot})
        
        # 2. Feed update to dispatcher
        # Since Flask is sync and aiogram is async, we need to run this in an event loop.
        # PythonAnywhere WSGI workers are synchronous.
        
        async def process_update():
            await dp.feed_update(bot, update)
            
        # Run the async process_update in the existing loop
        loop.run_until_complete(process_update())
        
        return "OK", 200
        
    except Exception as e:
        logger.error(f"Webhook processing error: {e}")
        return f"Error: {e}", 500

if __name__ == '__main__':
    # Local testing only
    app.run(host='0.0.0.0', port=5000)
