import logging
import telebot
from apscheduler.schedulers.background import BackgroundScheduler

import database
from config import BOT_TOKEN
from handlers import register_handlers
from scheduler import background_job
import time

def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(name)s - %(message)s")
    
    if BOT_TOKEN == "YOUR_TELEGRAM_BOT_TOKEN_HERE" or not BOT_TOKEN:
        logging.error("BOT_TOKEN is not set properly in config.py")
        return
        
    database.init_db()

    bot = telebot.TeleBot(BOT_TOKEN)
    register_handlers(bot)
    
    # Start the background tasks
    scheduler = BackgroundScheduler()
    scheduler.add_job(background_job, 'interval', seconds=30, args=[bot])
    scheduler.start()

    logging.info("Starting Telegram Bot (Zero Dependency Framework)...")
    try:
        bot.infinity_polling()
    finally:
        scheduler.shutdown()

if __name__ == "__main__":
    main()
