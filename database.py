import sqlite3
import datetime
import threading
from config import DB_PATH, STATUS_FREE

local = threading.local()

def get_db():
    if not hasattr(local, 'connection'):
        local.connection = sqlite3.connect(DB_PATH)
        local.connection.row_factory = sqlite3.Row
    return local.connection

def init_db():
    db = get_db()
    with db:
        db.execute('''
            CREATE TABLE IF NOT EXISTS machine_state (
                id INTEGER PRIMARY KEY,
                status TEXT NOT NULL,
                current_user_id INTEGER,
                current_user_name TEXT,
                start_time TIMESTAMP,
                end_time TIMESTAMP,
                duration INTEGER
            )
        ''')
        
        row1 = db.execute('SELECT COUNT(*) FROM machine_state WHERE id = 1').fetchone()
        if row1[0] == 0:
            db.execute('INSERT INTO machine_state (id, status) VALUES (1, ?)', (STATUS_FREE,))
            
        row2 = db.execute('SELECT COUNT(*) FROM machine_state WHERE id = 2').fetchone()
        if row2[0] == 0:
            db.execute('INSERT INTO machine_state (id, status) VALUES (2, ?)', (STATUS_FREE,))

        db.execute('''
            CREATE TABLE IF NOT EXISTS queue (
                user_id INTEGER PRIMARY KEY,
                user_name TEXT,
                gender TEXT,
                joined_at TIMESTAMP
            )
        ''')
        try:
            db.execute('ALTER TABLE queue ADD COLUMN gender TEXT')
        except sqlite3.OperationalError:
            pass

        db.execute('''
            CREATE TABLE IF NOT EXISTS skip_timers (
                user_id INTEGER PRIMARY KEY,
                expires_at TIMESTAMP
            )
        ''')

        db.execute('''
            CREATE TABLE IF NOT EXISTS user_prefs (
                user_id INTEGER PRIMARY KEY,
                lang TEXT DEFAULT 'en',
                gender TEXT
            )
        ''')
        try:
            db.execute('ALTER TABLE user_prefs ADD COLUMN gender TEXT')
        except sqlite3.OperationalError:
            pass

def _gender_to_machine(gender: str) -> int:
    return 2 if gender == 'F' else 1

def get_machine_state(gender: str):
    m_id = _gender_to_machine(gender)
    db = get_db()
    row = db.execute('SELECT * FROM machine_state WHERE id = ?', (m_id,)).fetchone()
    return dict(row)

def set_machine_busy(gender: str, user_id: int, user_name: str, duration: int, start_time: datetime.datetime, end_time: datetime.datetime):
    m_id = _gender_to_machine(gender)
    db = get_db()
    with db:
        db.execute('''
            UPDATE machine_state
            SET status = 'BUSY', current_user_id = ?, current_user_name = ?, start_time = ?, end_time = ?, duration = ?
            WHERE id = ?
        ''', (user_id, user_name, start_time, end_time, duration, m_id))

def set_machine_free(gender: str):
    m_id = _gender_to_machine(gender)
    db = get_db()
    with db:
        db.execute('''
            UPDATE machine_state
            SET status = 'FREE', current_user_id = NULL, current_user_name = NULL, start_time = NULL, end_time = NULL, duration = NULL
            WHERE id = ?
        ''', (m_id,))

def set_machine_broken(gender: str):
    m_id = _gender_to_machine(gender)
    db = get_db()
    with db:
        db.execute('''
            UPDATE machine_state
            SET status = 'BROKEN', current_user_id = NULL, current_user_name = NULL, start_time = NULL, end_time = NULL, duration = NULL
            WHERE id = ?
        ''', (m_id,))

def add_to_queue(gender: str, user_id: int, user_name: str):
    db = get_db()
    with db:
        now = datetime.datetime.now()
        db.execute('''
            INSERT OR IGNORE INTO queue (user_id, user_name, gender, joined_at)
            VALUES (?, ?, ?, ?)
        ''', (user_id, user_name, gender, now))

def remove_from_queue(user_id: int):
    db = get_db()
    with db:
        db.execute('DELETE FROM queue WHERE user_id = ?', (user_id,))

def get_queue(gender: str):
    db = get_db()
    rows = db.execute('SELECT * FROM queue WHERE gender = ? ORDER BY joined_at ASC', (gender,)).fetchall()
    return [dict(row) for row in rows]

def clear_queue(gender: str):
    db = get_db()
    with db:
        db.execute('DELETE FROM queue WHERE gender = ?', (gender,))

def get_user_position(user_id: int, gender: str):
    queue = get_queue(gender)
    for index, user in enumerate(queue):
        if user['user_id'] == user_id:
            return index + 1
    return None

def set_skip_timer(user_id: int, expires_at: datetime.datetime):
    db = get_db()
    with db:
        db.execute('''
            INSERT OR REPLACE INTO skip_timers (user_id, expires_at)
            VALUES (?, ?)
        ''', (user_id, expires_at))

def remove_skip_timer(user_id: int):
    db = get_db()
    with db:
        db.execute('DELETE FROM skip_timers WHERE user_id = ?', (user_id,))

def get_all_skip_timers():
     db = get_db()
     rows = db.execute('SELECT * FROM skip_timers').fetchall()
     return [dict(row) for row in rows]

def get_user_prefs(user_id: int) -> dict:
    db = get_db()
    row = db.execute('SELECT lang, gender FROM user_prefs WHERE user_id = ?', (user_id,)).fetchone()
    if row:
        return {'lang': row['lang'], 'gender': row['gender']}
    return {'lang': 'en', 'gender': None}

def set_user_lang(user_id: int, lang: str):
    db = get_db()
    with db:
        db.execute('''
            INSERT INTO user_prefs (user_id, lang) VALUES (?, ?)
            ON CONFLICT(user_id) DO UPDATE SET lang=excluded.lang
        ''', (user_id, lang))

def set_user_gender(user_id: int, gender: str):
    db = get_db()
    with db:
        db.execute('''
            INSERT INTO user_prefs (user_id, gender) VALUES (?, ?)
            ON CONFLICT(user_id) DO UPDATE SET gender=excluded.gender
        ''', (user_id, gender))
