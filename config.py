import os

# Telegram Bot Token (Replace with your actual token from BotFather)
BOT_TOKEN = os.getenv("BOT_TOKEN", "8721396374:AAGWY0jo1l76yDWFZ20cdaFJYt4uGzlSegU")

# SQLite Database path
DB_PATH = "laundry.db"

# Admin IDs (Replace with the Telegram user IDs of the admins)
# Example: ADMIN_IDS = [123456789, 987654321]
ADMIN_IDS = []

# Time settings
DEFAULT_WASH_TIME = 60 # minutes
SKIP_TIMEOUT = 5 # minutes

# State constants
STATUS_FREE = "FREE"
STATUS_BUSY = "BUSY"
STATUS_BROKEN = "BROKEN"
