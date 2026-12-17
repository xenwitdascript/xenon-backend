import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / 'static'
TEMPLATES_DIR = BASE_DIR / 'templates'
DATA_DIR = BASE_DIR / 'data'
DATA_DIR.mkdir(parents=True, exist_ok=True)

APP_NAME = os.getenv('APP_NAME', 'Xenon Scripts')
APP_ENV = os.getenv('APP_ENV', 'production')
SECRET_KEY = os.getenv('SECRET_KEY', 'change-this-long-random-secret')

# Admin auth (dashboard)
ADMIN_USERNAME = os.getenv('ADMIN_USERNAME', 'admin')
# Preferred: ADMIN_PASSWORD_HASH (pbkdf2_sha256$...); fallback to ADMIN_PASSWORD for simple setups.
ADMIN_PASSWORD = os.getenv('ADMIN_PASSWORD', '')
ADMIN_PASSWORD_HASH = os.getenv('ADMIN_PASSWORD_HASH', '')

# Bot API auth (for existing Discord bot hosted on Pella)
BOT_API_TOKEN = os.getenv('BOT_API_TOKEN', '')

# Public/community
DEFAULT_DISCORD_INVITE = os.getenv('DISCORD_INVITE', 'https://discord.com/invite/gY5xgQy5hf')
DISCORD_WEBHOOK_URL = os.getenv('DISCORD_WEBHOOK_URL', '')  # optional: suggestion form forwarding

# Database
DATABASE_PATH = os.getenv('DATABASE_PATH', str(DATA_DIR / 'xenon.db'))

# Session
SESSION_COOKIE = 'xenon_admin_session'
SESSION_MAX_AGE = 60 * 60 * 12  # 12 hours
