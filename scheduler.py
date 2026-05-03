import datetime
import telebot
import database
from config import SKIP_TIMEOUT, STATUS_BUSY, STATUS_FREE
import keyboards
from locales import t

def check_machine_timeout(bot: telebot.TeleBot, gender: str):
    machine = database.get_machine_state(gender)
    if machine['status'] != STATUS_BUSY:
        return
        
    now = datetime.datetime.now()
    end_time_str = machine['end_time']
    if isinstance(end_time_str, str):
        try:
            end_time = datetime.datetime.fromisoformat(end_time_str)
        except ValueError:
            end_time = datetime.datetime.strptime(end_time_str, '%Y-%m-%d %H:%M:%S.%f')
    else:
        end_time = end_time_str
        
    if now >= end_time:
        user_id = machine['current_user_id']
        database.set_machine_free(gender)
        
        try:
            if user_id:
                prefs = database.get_user_prefs(user_id)
                lang = prefs['lang']
                bot.send_message(user_id, t('msg_time_finished', lang))
        except Exception as e:
            print(f"Could not notify user {user_id}: {e}")
            
        notify_next_in_queue_raw(bot, gender)

def check_skip_timers(bot: telebot.TeleBot):
    timers = database.get_all_skip_timers()
    now = datetime.datetime.now()
    
    for timer in timers:
        user_id = timer['user_id']
        expires_str = timer['expires_at']
        if isinstance(expires_str, str):
            try:
                expires_at = datetime.datetime.fromisoformat(expires_str)
            except ValueError:
                expires_at = datetime.datetime.strptime(expires_str, '%Y-%m-%d %H:%M:%S.%f')
        else:
            expires_at = expires_str
            
        if now >= expires_at:
            prefs = database.get_user_prefs(user_id)
            gender = prefs['gender']
            
            database.remove_from_queue(user_id)
            database.remove_skip_timer(user_id)
            
            try:
                lang = prefs['lang']
                bot.send_message(user_id, t('msg_skipped', lang))
            except Exception:
                pass
                
            if gender:
                notify_next_in_queue_raw(bot, gender)

def notify_next_in_queue_raw(bot: telebot.TeleBot, gender: str):
    queue = database.get_queue(gender)
    if not queue:
        return
        
    next_user_id = queue[0]['user_id']
    expires_at = datetime.datetime.now() + datetime.timedelta(minutes=SKIP_TIMEOUT)
    database.set_skip_timer(next_user_id, expires_at)
    
    try:
        prefs = database.get_user_prefs(next_user_id)
        lang = prefs['lang']
        bot.send_message(
            next_user_id, 
            t('msg_your_turn', lang),
            reply_markup=keyboards.get_main_menu_kb(lang)
        )
    except Exception as e:
        print(f"Could not notify next user {next_user_id}: {e}")

def background_job(bot: telebot.TeleBot):
    try:
        check_machine_timeout(bot, 'M')
        check_machine_timeout(bot, 'F')
        check_skip_timers(bot)
    except Exception as e:
        print(f"Error in scheduler: {e}")
