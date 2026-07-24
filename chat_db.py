import sqlite3
import datetime
import bcrypt

DB_FILE = 'chat_history.db'

def init_db():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS sessions (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, created_at TEXT)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY AUTOINCREMENT, session_id INTEGER, role TEXT, content TEXT, created_at TEXT, FOREIGN KEY (session_id) REFERENCES sessions(id))''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, created_at TEXT)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS usage_log (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT, session_id INTEGER, timestamp TEXT, input_tokens INTEGER DEFAULT 0, output_tokens INTEGER DEFAULT 0)''')
    conn.commit()
    conn.close()

def create_session(title='New Chat'):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    now = datetime.datetime.now().isoformat()
    cursor.execute('INSERT INTO sessions (title, created_at) VALUES (?, ?)', (title, now))
    conn.commit()
    session_id = cursor.lastrowid
    conn.close()
    return session_id

def save_message(session_id, role, content):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    now = datetime.datetime.now().isoformat()
    cursor.execute('INSERT INTO messages (session_id, role, content, created_at) VALUES (?, ?, ?, ?)', (session_id, role, content, now))
    conn.commit()
    conn.close()

def get_sessions():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('SELECT id, title, created_at FROM sessions ORDER BY created_at DESC')
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_messages(session_id):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('SELECT role, content FROM messages WHERE session_id = ? ORDER BY id', (session_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def update_session_title(session_id, title):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('UPDATE sessions SET title = ? WHERE id = ?', (title, session_id))
    conn.commit()
    conn.close()

def register_user(username, password):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    now = datetime.datetime.now().isoformat()
    password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    try:
        cursor.execute('INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)', (username, password_hash, now))
        conn.commit()
        return True, 'Registration successful'
    except sqlite3.IntegrityError:
        return False, 'Username already exists'
    finally:
        conn.close()

def verify_user(username, password):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('SELECT id, password_hash FROM users WHERE username = ?', (username,))
    row = cursor.fetchone()
    conn.close()
    if row is None:
        return False, 'Invalid username or password'
    user_id, stored_hash = row
    if bcrypt.checkpw(password.encode(), stored_hash.encode()):
        return True, 'Login successful'
    else:
        return False, 'Invalid username or password'

def log_usage(username, session_id, input_tokens, output_tokens):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    now = datetime.datetime.now().isoformat()
    cursor.execute('INSERT INTO usage_log (username, session_id, timestamp, input_tokens, output_tokens) VALUES (?, ?, ?, ?, ?)',
                   (username, session_id, now, input_tokens, output_tokens))
    conn.commit()
    conn.close()

def get_daily_count(username):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    today = datetime.date.today().isoformat()
    cursor.execute('SELECT COUNT(*), COALESCE(SUM(input_tokens), 0), COALESCE(SUM(output_tokens), 0) FROM usage_log WHERE username = ? AND timestamp LIKE ?', (username, today + '%'))
    row = cursor.fetchone()
    conn.close()
    return {'count': row[0], 'input_tokens': row[1], 'output_tokens': row[2]}
