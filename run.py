import os
import sys
import subprocess
import importlib.util
from pathlib import Path
import asyncio

# --- HELPER FUNCTIONS ---
def print_step(step):
    print(f"\n{'='*10} {step} {'='*10}")

def check_dependencies():
    print_step("1. Checking Dependencies")
    req_file = Path("requirements.txt")
    if not req_file.exists():
        print("❌ requirements.txt not found!")
        return False
    
    # Check for critical package
    if importlib.util.find_spec("aiohttp_socks") is None or importlib.util.find_spec("flask") is None:
        print("⚠️  Dependencies missing. Installing from requirements.txt...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
            print("✅ Dependencies installed.")
        except subprocess.CalledProcessError:
            print("❌ Failed to install dependencies.")
            return False
    else:
        print("✅ All dependencies appear to be installed.")
    return True

def check_env():
    print_step("2. Checking Configuration")
    env_file = Path(".env")
    if not env_file.exists():
        print("❌ .env file missing!")
        token = input("Enter your Telegram BOT_TOKEN to create .env file: ").strip()
        if token:
            with open(".env", "w") as f:
                f.write(f"BOT_TOKEN={token}\n")
            print("✅ .env file created.")
        else:
            print("❌ No token provided. Exiting.")
            return False
    else:
        print("✅ .env file found.")
    return True

def setup_webhook_logic():
    print_step("3. Setting Webhook")
    
    # Try to import set_webhook function
    try:
        from set_webhook import set_webhook
    except ImportError:
        print("❌ Could not import set_webhook.py")
        return

    # Deduce default URL from PythonAnywhere environment
    username = os.environ.get("USER") # PythonAnywhere sets this to your username
    default_url = ""
    if username:
        default_url = f"https://{username}.pythonanywhere.com/webhook"
    
    print(f"Detected default URL: {default_url}" if default_url else "No default URL detected.")
    
    url = input(f"Enter Webhook URL (Press Enter for '{default_url}'): ").strip()
    if not url and default_url:
        url = default_url
    
    if not url:
        print("❌ No URL provided. Skipping webhook setup.")
        return

    print(f"Attempting to set webhook to: {url}")
    try:
        asyncio.run(set_webhook(url))
    except Exception as e:
        print(f"❌ Error setting webhook: {e}")

def final_instructions():
    print_step("4. Final Instructions")
    print("✅ Configuration and Dependencies are ready.")
    print("\n⚠️  IMPORTANT: YOU MUST DO THIS MANUALLY ON PYTHONANYWHERE WEB TAB ⚠️")
    print("-" * 60)
    print("1. Go to the 'Web' tab in your PythonAnywhere Dashboard.")
    print(f"2. Ensure 'Source code' path is set to: {os.getcwd()}")
    print("3. Click on the 'WSGI configuration file' link.")
    print("4. Paste the following code into that file (replace existing content):")
    print("-" * 60)
    
    wsgi_code = f"""
import sys
import os

# 1. Add your project directory to the sys.path
project_home = '{os.getcwd()}'
if project_home not in sys.path:
    sys.path = [project_home] + sys.path

# 2. Set Proxy Environment Variable
os.environ["PYTHONANYWHERE_DOMAIN"] = "true"

# 3. Import the Flask app
from flask_app import app as application
    """
    print(wsgi_code.strip())
    print("-" * 60)
    print("5. Save the file.")
    print("6. Click the big green 'Reload' button on the Web tab.")
    print("7. Done! Your bot is live.")

def main():
    print("🚀 Starting PythonAnywhere Auto-Setup 🚀")
    
    if not check_dependencies(): return
    if not check_env(): return
    
    setup_webhook_logic()
    
    final_instructions()

if __name__ == "__main__":
    main()
