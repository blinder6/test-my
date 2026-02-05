import sys
import os
import traceback

print("🔍 Debugging Flask App Import...")

try:
    # Mimic the WSGI environment variable
    os.environ["PYTHONANYWHERE_DOMAIN"] = "true"
    
    # Try importing the app
    import flask_app
    print("✅ Successfully imported flask_app!")
    
    # Try initializing the bot (simulating startup)
    import asyncio
    loop = asyncio.get_event_loop()
    print("✅ Asyncio loop obtained.")
    
    # Check if bot is initialized
    if flask_app.bot:
        print("✅ Bot object initialized.")
    else:
        print("⚠️ Bot object is None (init failed silently?)")
        
except Exception:
    print("\n❌ CRITICAL ERROR during import/setup:")
    traceback.print_exc()
