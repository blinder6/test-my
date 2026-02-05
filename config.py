from dataclasses import dataclass
from typing import List
from os import getenv
from dotenv import load_dotenv
from pathlib import Path
import os

# Robust .env loading
env_path = Path(__file__).parent / '.env'
if env_path.exists():
    print(f"Loading .env from: {env_path}")
    load_dotenv(dotenv_path=env_path)
else:
    print("Loading .env from default location")
    load_dotenv()

@dataclass
class Config:
    bot_token: str = getenv("BOT_TOKEN")
    
    def __post_init__(self):
        # Hardcoded IDs for stability
        self.creator_id = 7957562952
        self.owner_ids = [7957562952]
        self.admin_ids = [7957562952]
        
        # Log loaded config
        print(f"Config loaded: Creator={self.creator_id}, Admins={self.admin_ids}")
        
        try:
            # Optional overrides from env (commented out for now to ensure fix)
            # self.creator_id = int(getenv("CREATOR_ID")) if getenv("CREATOR_ID") else self.creator_id
            pass
        except ValueError:
            pass

        try:
            # owner_ids_str = getenv("OWNER_IDS")
            # ...
            pass
        except Exception:
            pass

        try:
            # admin_ids_str = getenv("ADMIN_IDS")
            # ...
            pass
        except Exception:
            pass
            
        # Hardcoded Channel IDs as per requirement
        self.male_channel_id = -1003719785991
        self.female_channel_id = -1003810248446
            
        try:
            self.log_channel_id = int(getenv("LOG_CHANNEL_ID")) if getenv("LOG_CHANNEL_ID") else 0
        except ValueError:
            self.log_channel_id = 0
            
        try:
            self.final_private_channel_id = int(getenv("FINAL_PRIVATE_CHANNEL_ID")) if getenv("FINAL_PRIVATE_CHANNEL_ID") else 0
        except ValueError:
            self.final_private_channel_id = 0
            
        self.required_contact_id = getenv("REQUIRED_CONTACT_ID")

config = Config()
