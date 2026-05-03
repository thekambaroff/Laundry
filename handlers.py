import datetime
import telebot
from telebot.types import Message, CallbackQuery

import database
import keyboards
from config import ADMIN_IDS, STATUS_FREE, STATUS_BUSY, STATUS_BROKEN, DEFAULT_WASH_TIME
from locales import t

def format_status_text(lang='en', gender='M') -> str:
    machine = database.get_machine_state(gender)
    queue = database.get_queue(gender)
    
    if machine['status'] == STATUS_FREE:
        t_status = t('msg_status_free', lang)
        status_emoji = "🟢"
    elif machine['status'] == STATUS_BUSY:
        t_status = t('msg_status_busy', lang)
        status_emoji = "🔴"
    else:
        t_status = t('msg_status_broken', lang)
        status_emoji = "🛠"

    text = f"{t('txt_status_title', lang)} {status_emoji} {t_status}\n\n"
    
    if machine['status'] == STATUS_BUSY:
        now = datetime.datetime.now()
        end_time_str = machine['end_time']
        if isinstance(end_time_str, str):
            try:
                end_time = datetime.datetime.fromisoformat(end_time_str)
            except ValueError:
                end_time = datetime.datetime.strptime(end_time_str, '%Y-%m-%d %H:%M:%S.%f')
        else:
            end_time = end_time_str
            
        remaining = int((end_time - now).total_seconds() / 60)
        if remaining < 0:
            remaining = 0
            
        text += f"{t('txt_current_user', lang)} {machine['current_user_name']}\n"
        text += f"{t('txt_remaining', lang)} ~{remaining} min\n"
        text += f"{t('txt_est_end', lang)} {end_time.strftime('%H:%M')}\n\n"
        
    text += f"{t('txt_queue_list', lang)} ({len(queue)}):\n"
    if len(queue) == 0:
        text += f"{t('msg_queue_empty', lang)}\n"
    else:
        for i, u in enumerate(queue):
            text += f"{i+1}. {u['user_name']}\n"
            
    return text

def check_setup(bot, message_or_call):
    # Returns (lang, gender) if all setups complete, None if diverted.
    user_id = message_or_call.from_user.id
    prefs = database.get_user_prefs(user_id)
    chat_id = message_or_call.chat.id if hasattr(message_or_call, 'chat') else message_or_call.message.chat.id
    
    # If no gender selected, we prompt.
    if not prefs['gender']:
        # But first, they need a lang to parse gender prompt.
        if 'lang' not in prefs or not prefs['lang']:
            bot.send_message(chat_id, "🌍 Please choose your language:", reply_markup=keyboards.get_language_kb())
            return None
        else:
            bot.send_message(chat_id, t('start_choose_gender', prefs['lang']), reply_markup=keyboards.get_gender_kb(prefs['lang']))
            return None
    return prefs['lang'], prefs['gender']

def register_handlers(bot: telebot.TeleBot):
    
    @bot.message_handler(commands=['start', 'status'])
    def cmd_start_status(message: Message):
        user_id = message.from_user.id
        prefs = database.get_user_prefs(user_id)
        
        # If no gender selected, prompt language selection
        if not prefs['gender']:
            bot.send_message(
                message.chat.id, 
                t('start_choose_lang', 'en'),
                reply_markup=keyboards.get_language_kb(), 
                parse_mode="Markdown"
            )
            return

        lang, gender = prefs['lang'], prefs['gender']
        text = format_status_text(lang, gender)
        bot.send_message(message.chat.id, text, reply_markup=keyboards.get_main_menu_kb(lang), parse_mode="Markdown")

    @bot.callback_query_handler(func=lambda call: call.data.startswith("lang_"))
    def cb_language(call: CallbackQuery):
        lang = call.data.split("_")[1]
        user_id = call.from_user.id
        database.set_user_lang(user_id, lang)
        
        bot.answer_callback_query(call.id, t('msg_lang_saved', lang))
        
        # Next step: gender
        prefs = database.get_user_prefs(user_id)
        if not prefs['gender']:
            bot.edit_message_text(t('start_choose_gender', lang), call.message.chat.id, call.message.message_id, reply_markup=keyboards.get_gender_kb(lang))
        else:
            text = format_status_text(lang, prefs['gender'])
            bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=keyboards.get_main_menu_kb(lang), parse_mode="Markdown")

    @bot.callback_query_handler(func=lambda call: call.data.startswith("gender_"))
    def cb_gender(call: CallbackQuery):
        gender = call.data.split("_")[1]
        user_id = call.from_user.id
        prefs = database.get_user_prefs(user_id)
        lang = prefs['lang']
        
        if prefs['gender']:
            bot.answer_callback_query(call.id, "You already set your gender!", show_alert=True)
            text = format_status_text(lang, prefs['gender'])
            bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=keyboards.get_main_menu_kb(lang), parse_mode="Markdown")
            return
            
        database.set_user_gender(user_id, gender)
        bot.answer_callback_query(call.id, t('msg_gender_saved', lang))
        
        text = format_status_text(lang, gender)
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=keyboards.get_main_menu_kb(lang), parse_mode="Markdown")

    @bot.callback_query_handler(func=lambda call: call.data == "cmd_status")
    def cb_status(call: CallbackQuery):
        setup = check_setup(bot, call)
        if not setup: return
        lang, gender = setup
        
        text = format_status_text(lang, gender)
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=keyboards.get_main_menu_kb(lang), parse_mode="Markdown")
        bot.answer_callback_query(call.id)

    @bot.callback_query_handler(func=lambda call: call.data == "cmd_view_queue")
    def cb_view_queue(call: CallbackQuery):
        setup = check_setup(bot, call)
        if not setup: return
        lang, gender = setup
        
        queue = database.get_queue(gender)
        machine = database.get_machine_state(gender)
        
        now = datetime.datetime.now()
        remaining = 0
        if machine['status'] == STATUS_BUSY:
            end_time_str = machine['end_time']
            if isinstance(end_time_str, str):
                try:
                    end_time = datetime.datetime.fromisoformat(end_time_str)
                except ValueError:
                    end_time = datetime.datetime.strptime(end_time_str, '%Y-%m-%d %H:%M:%S.%f')
            else:
                end_time = end_time_str
            if end_time:
                remaining = int((end_time - now).total_seconds() / 60)
                if remaining < 0: remaining = 0
                
        text = f"{t('txt_queue_list', lang)}:\n\n"
        if not queue:
            text += t('msg_queue_empty', lang)
        else:
            for i, u in enumerate(queue):
                pos = i + 1
                wait_time = remaining + (i * DEFAULT_WASH_TIME)
                est_start = now + datetime.timedelta(minutes=wait_time)
                text += f"*{pos}. {u['user_name']}*\n"
                text += f"  └ Wait: ~{wait_time} min | Est. start: {est_start.strftime('%H:%M')}\n"
                
        bot.answer_callback_query(call.id)
        bot.send_message(call.message.chat.id, text, reply_markup=keyboards.get_main_menu_kb(lang), parse_mode="Markdown")

    @bot.callback_query_handler(func=lambda call: call.data == "cmd_join_queue")
    def cb_join_queue(call: CallbackQuery):
        setup = check_setup(bot, call)
        if not setup: return
        lang, gender = setup
        
        user_id = call.from_user.id
        user_name = call.from_user.username or call.from_user.first_name
        
        machine = database.get_machine_state(gender)
        if machine['status'] != STATUS_BUSY:
            bot.answer_callback_query(call.id, t('msg_machine_free', lang), show_alert=True)
            return
            
        pos = database.get_user_position(user_id, gender)
        if pos:
            bot.answer_callback_query(call.id, t('msg_already_in_queue', lang, pos), show_alert=True)
            return
            
        database.add_to_queue(gender, user_id, user_name)
        new_pos = database.get_user_position(user_id, gender)
        bot.answer_callback_query(call.id, t('msg_joined_queue', lang, new_pos), show_alert=True)
        
        text = format_status_text(lang, gender)
        try:
            bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=keyboards.get_main_menu_kb(lang), parse_mode="Markdown")
        except telebot.apihelper.ApiTelegramException:
            pass

    @bot.callback_query_handler(func=lambda call: call.data == "cmd_leave_queue")
    def cb_leave_queue(call: CallbackQuery):
        setup = check_setup(bot, call)
        if not setup: return
        lang, gender = setup
        
        user_id = call.from_user.id
        pos = database.get_user_position(user_id, gender)
        
        if not pos:
            bot.answer_callback_query(call.id, t('msg_not_in_queue', lang), show_alert=True)
            return
            
        database.remove_from_queue(user_id)
        database.remove_skip_timer(user_id)
        bot.answer_callback_query(call.id, t('msg_left_queue', lang), show_alert=True)
        
        text = format_status_text(lang, gender)
        try:
            bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=keyboards.get_main_menu_kb(lang), parse_mode="Markdown")
        except telebot.apihelper.ApiTelegramException:
            pass

    @bot.callback_query_handler(func=lambda call: call.data == "cmd_take_key")
    def cb_take_key(call: CallbackQuery):
        setup = check_setup(bot, call)
        if not setup: return
        lang, gender = setup
        
        user_id = call.from_user.id
        machine = database.get_machine_state(gender)
        
        if machine['status'] == STATUS_BUSY:
            bot.answer_callback_query(call.id, t('msg_already_busy', lang), show_alert=True)
            return
            
        if machine['status'] == STATUS_BROKEN:
            bot.answer_callback_query(call.id, t('msg_machine_broken', lang), show_alert=True)
            return
            
        queue = database.get_queue(gender)
        if queue:
            first_person = queue[0]
            if first_person['user_id'] != user_id:
                pos = database.get_user_position(user_id, gender)
                if pos:
                    bot.answer_callback_query(call.id, t('msg_not_first', lang, pos), show_alert=True)
                else:
                    bot.answer_callback_query(call.id, t('msg_not_in_q_at_all', lang, len(queue)), show_alert=True)
                return

        bot.edit_message_text(t('msg_ask_duration', lang), call.message.chat.id, call.message.message_id, reply_markup=keyboards.get_time_selection_kb(lang))
        bot.answer_callback_query(call.id)

    @bot.callback_query_handler(func=lambda call: call.data.startswith("time_"))
    def cb_time_selection(call: CallbackQuery):
        setup = check_setup(bot, call)
        if not setup: return
        lang, gender = setup
        
        user_id = call.from_user.id
        user_name = call.from_user.username or call.from_user.first_name
        data = call.data.split('_')[1]
        
        if data == "custom":
            msg = bot.send_message(call.message.chat.id, t('msg_ask_custom', lang))
            bot.register_next_step_handler(msg, process_custom_time)
            bot.answer_callback_query(call.id)
            return
            
        duration = int(data)
        apply_take_key(bot, call.message, user_id, user_name, duration, lang, gender)
        bot.answer_callback_query(call.id)

    def process_custom_time(message: Message):
        setup = check_setup(bot, message)
        if not setup: return
        lang, gender = setup
        user_id = message.from_user.id
        
        if not message.text.isdigit():
            bot.send_message(message.chat.id, t('msg_invalid_time', lang))
            return
            
        duration = int(message.text)
        if duration <= 0 or duration > 300:
            bot.send_message(message.chat.id, t('msg_invalid_time', lang))
            return
            
        user_name = message.from_user.username or message.from_user.first_name
        apply_take_key(bot, message, user_id, user_name, duration, lang, gender)

    def apply_take_key(bot: telebot.TeleBot, message: Message, user_id: int, user_name: str, duration: int, lang: str, gender: str):
        machine = database.get_machine_state(gender)
        if machine['status'] == STATUS_BUSY:
            bot.send_message(message.chat.id, t('msg_someone_else_took', lang))
            return
            
        queue = database.get_queue(gender)
        if queue and queue[0]['user_id'] == user_id:
            database.remove_from_queue(user_id)
            
        database.remove_skip_timer(user_id)
            
        now = datetime.datetime.now()
        end_time = now + datetime.timedelta(minutes=duration)
        database.set_machine_busy(gender, user_id, user_name, duration, now, end_time)
        
        text = t('msg_took_key', lang, (duration, end_time.strftime('%H:%M')))
        try:
            bot.edit_message_text(text, message.chat.id, message.message_id, reply_markup=keyboards.get_main_menu_kb(lang))
        except Exception:
            bot.send_message(message.chat.id, text, reply_markup=keyboards.get_main_menu_kb(lang))

    @bot.callback_query_handler(func=lambda call: call.data == "cmd_finish_early")
    def cb_finish_early(call: CallbackQuery):
        setup = check_setup(bot, call)
        if not setup: return
        lang, gender = setup
        
        user_id = call.from_user.id
        machine = database.get_machine_state(gender)
        
        if machine['status'] == STATUS_BUSY and machine['current_user_id'] == user_id:
            bot.edit_message_text(t('msg_confirm_finish', lang), call.message.chat.id, call.message.message_id, reply_markup=keyboards.get_confirm_finish_kb(lang))
        else:
            bot.answer_callback_query(call.id, t('msg_not_using', lang), show_alert=True)
            cb_main_menu(call)

    @bot.callback_query_handler(func=lambda call: call.data == "finish_yes")
    def cb_finish_yes(call: CallbackQuery):
        setup = check_setup(bot, call)
        if not setup: return
        lang, gender = setup
        
        user_id = call.from_user.id
        machine = database.get_machine_state(gender)
        
        if machine['status'] == STATUS_BUSY and machine['current_user_id'] == user_id:
            database.set_machine_free(gender)
            bot.answer_callback_query(call.id, t('msg_finished_early', lang), show_alert=True)
            import scheduler
            scheduler.notify_next_in_queue_raw(bot, gender)
            cb_main_menu(call)
        else:
            bot.answer_callback_query(call.id, t('msg_not_using', lang), show_alert=True)
            cb_main_menu(call)

    @bot.callback_query_handler(func=lambda call: call.data == "finish_no")
    def cb_finish_no(call: CallbackQuery):
        cb_main_menu(call)

    # --- Admin Handlers ---
    @bot.message_handler(commands=['admin'])
    def cmd_admin(message: Message):
        is_admin = getattr(message.from_user, 'id', None) in ADMIN_IDS or str(message.from_user.id) in ADMIN_IDS or getattr(message.from_user, 'username', '') in ADMIN_IDS
        if not is_admin:
            bot.send_message(message.chat.id, "You are not an admin.")
            return
        bot.send_message(message.chat.id, "Admin Controls:", reply_markup=keyboards.get_admin_menu_kb())

    @bot.callback_query_handler(func=lambda call: call.data == "cmd_main_menu")
    def cb_main_menu(call: CallbackQuery):
        setup = check_setup(bot, call)
        if not setup: return
        lang, gender = setup
        
        text = format_status_text(lang, gender)
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=keyboards.get_main_menu_kb(lang), parse_mode="Markdown")
        bot.answer_callback_query(call.id)

    @bot.callback_query_handler(func=lambda call: call.data == "cmd_admin_menu")
    def cb_admin_menu(call: CallbackQuery):
        bot.edit_message_text("Admin Controls:", call.message.chat.id, call.message.message_id, reply_markup=keyboards.get_admin_menu_kb())
        bot.answer_callback_query(call.id)

    @bot.callback_query_handler(func=lambda call: call.data.startswith("admin_"))
    def cb_admin_actions(call: CallbackQuery):
        is_admin = call.from_user.id in ADMIN_IDS or str(call.from_user.id) in ADMIN_IDS or call.from_user.username in ADMIN_IDS
        if not is_admin:
            bot.answer_callback_query(call.id, "You are not an admin.", show_alert=True)
            return
            
        action = call.data
        if action.startswith("admin_ff_"):
            g = action.split("_")[-1]
            database.set_machine_free(g)
            bot.answer_callback_query(call.id, f"Machine ({g}) forced to FREE.", show_alert=True)
            
        elif action.startswith("admin_cq_"):
            g = action.split("_")[-1]
            database.clear_queue(g)
            bot.answer_callback_query(call.id, f"Queue ({g}) cleared.", show_alert=True)
            
        elif action.startswith("admin_sb_"):
            g = action.split("_")[-1]
            machine = database.get_machine_state(g)
            if machine['status'] == STATUS_BROKEN:
                database.set_machine_free(g)
                bot.answer_callback_query(call.id, f"Machine ({g}) set to FREE.", show_alert=True)
            else:
                database.set_machine_broken(g)
                bot.answer_callback_query(call.id, f"Machine ({g}) set to BROKEN.", show_alert=True)
        cb_admin_menu(call)
