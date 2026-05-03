from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from locales import t

def get_language_kb():
    keyboard = InlineKeyboardMarkup()
    keyboard.row(
        InlineKeyboardButton(text="🇺🇿 UZB", callback_data="lang_uz"),
        InlineKeyboardButton(text="🇷🇺 RUS", callback_data="lang_ru"),
        InlineKeyboardButton(text="🇬🇧 ENG", callback_data="lang_en")
    )
    return keyboard

def get_gender_kb(lang='en'):
    keyboard = InlineKeyboardMarkup()
    keyboard.row(
        InlineKeyboardButton(text=t('btn_boy', lang), callback_data="gender_M"),
        InlineKeyboardButton(text=t('btn_girl', lang), callback_data="gender_F")
    )
    return keyboard

def get_main_menu_kb(lang='en'):
    keyboard = InlineKeyboardMarkup()
    keyboard.row(InlineKeyboardButton(text=t('btn_status', lang), callback_data="cmd_status"))
    keyboard.row(
        InlineKeyboardButton(text=t('btn_take_key', lang), callback_data="cmd_take_key"),
        InlineKeyboardButton(text=t('btn_finish_early', lang), callback_data="cmd_finish_early")
    )
    keyboard.row(
        InlineKeyboardButton(text=t('btn_join_queue', lang), callback_data="cmd_join_queue"),
        InlineKeyboardButton(text=t('btn_leave_queue', lang), callback_data="cmd_leave_queue")
    )
    keyboard.row(InlineKeyboardButton(text=t('btn_view_queue', lang), callback_data="cmd_view_queue"))
    return keyboard

def get_confirm_finish_kb(lang='en'):
    keyboard = InlineKeyboardMarkup()
    keyboard.row(
        InlineKeyboardButton(text=t('btn_yes', lang), callback_data="finish_yes"),
        InlineKeyboardButton(text=t('btn_no', lang), callback_data="finish_no")
    )
    return keyboard

def get_time_selection_kb(lang='en'):
    keyboard = InlineKeyboardMarkup()
    keyboard.row(
        InlineKeyboardButton(text="60 min", callback_data="time_60"),
        InlineKeyboardButton(text="70 min", callback_data="time_70")
    )
    keyboard.row(
        InlineKeyboardButton(text="80 min", callback_data="time_80"),
        InlineKeyboardButton(text="90 min", callback_data="time_90")
    )
    keyboard.row(InlineKeyboardButton(text=t('btn_custom', lang), callback_data="time_custom"))
    return keyboard

def get_admin_menu_kb():
    # Admin commands might also need a gender context, but for MVP we will keep it simple.
    keyboard = InlineKeyboardMarkup()
    keyboard.row(
        InlineKeyboardButton(text="⚠️ Force Finish (Boys)", callback_data="admin_ff_M"),
        InlineKeyboardButton(text="⚠️ Force Finish (Girls)", callback_data="admin_ff_F")
    )
    keyboard.row(
        InlineKeyboardButton(text="🗑 Clear Queue (Boys)", callback_data="admin_cq_M"),
        InlineKeyboardButton(text="🗑 Clear Queue (Girls)", callback_data="admin_cq_F")
    )
    keyboard.row(
        InlineKeyboardButton(text="🛠 Break / Fix (Boys)", callback_data="admin_sb_M"),
        InlineKeyboardButton(text="🛠 Break / Fix (Girls)", callback_data="admin_sb_F")
    )
    keyboard.row(InlineKeyboardButton(text="🔙 Back to Main", callback_data="cmd_main_menu"))
    return keyboard
