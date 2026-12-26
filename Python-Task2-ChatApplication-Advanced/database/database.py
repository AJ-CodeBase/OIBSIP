
import hashlib
import secrets
import sqlite3
import os
import hmac

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_PATH = os.path.join(BASE_DIR, "chat_history.db")


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def hash_password(password):
    salt = secrets.token_bytes(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        600000
    )

    return salt, password_hash


def verify_password(password, salt, stored_hash):
    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        600000
    )

    return hmac.compare_digest(password_hash, stored_hash)


def register_user(username, password):
    salt, password_hash = hash_password(password)

    salt = salt.hex()
    password_hash = password_hash.hex()

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            INSERT INTO users (username, password_hash, salt)
            VALUES (?, ?, ?)
            """,
            (username, password_hash, salt)
        )

        connection.commit()
        return True

    except sqlite3.IntegrityError:
        return False

    finally:
        connection.close()
        

def login_user(username, password):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        "SELECT salt, password_hash FROM users WHERE username = ?",
        (username,)
    )

    user = cursor.fetchone()
    connection.close()

    if user is None:
        return False

    salt = bytes.fromhex(user[0])
    stored_hash = bytes.fromhex(user[1])

    return verify_password(password, salt, stored_hash)


def create_room(room_name, username):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            "SELECT user_id FROM users WHERE username = ?",
            (username,)
        )

        user = cursor.fetchone()

        if user is None:
            return False

        cursor.execute(
            """
            INSERT INTO rooms (room_name, created_by)
            VALUES (?, ?)
            """,
            (room_name, user[0])
        )

        room_id = cursor.lastrowid

        cursor.execute(
            """
            INSERT INTO room_members (room_id, user_id)
            VALUES (?, ?)
            """,
            (room_id, user[0])
        )

        connection.commit()
        return True

    except sqlite3.IntegrityError:
        connection.rollback()
        return False

    finally:
        connection.close()

def join_room(room_name, username):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            "SELECT user_id FROM users WHERE username = ?",
            (username,)
        )

        user = cursor.fetchone()

        if user is None:
            return None

        cursor.execute(
            "SELECT room_id FROM rooms WHERE room_name = ?",
            (room_name,)
        )

        room = cursor.fetchone()

        if room is None:
            return None

        cursor.execute(
            """
            INSERT OR IGNORE INTO room_members (room_id, user_id)
            VALUES (?, ?)
            """,
            (room[0], user[0])
        )

        connection.commit()
        return room[0]

    except sqlite3.Error:
        connection.rollback()
        return None

    finally:
        connection.close()

def get_all_rooms():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        "SELECT room_id, room_name FROM rooms ORDER BY room_name"
    )

    rooms = cursor.fetchall()
    connection.close()

    return rooms

def save_message(room_id, username, message):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            "SELECT user_id FROM users WHERE username = ?",
            (username,)
        )

        user = cursor.fetchone()

        if user is None:
            return False

        cursor.execute(
            "SELECT room_id FROM rooms WHERE room_id = ?",
            (room_id,)
        )

        room = cursor.fetchone()

        if room is None:
            return False

        cursor.execute(
            """
            INSERT INTO messages (room_id, user_id, message)
            VALUES (?, ?, ?)
            """,
            (room_id, user[0], message)
        )

        connection.commit()
        return True

    except sqlite3.Error as error:
        connection.rollback()
        print("Database Error:", error)
        return False

    finally:
        connection.close()
        
def get_message_history(room_id):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT users.username, messages.message, messages.timestamp
        FROM messages
        JOIN users ON messages.user_id = users.user_id
        WHERE messages.room_id = ?
        ORDER BY messages.timestamp ASC
        """,
        (room_id,)
    )

    messages = cursor.fetchall()
    connection.close()

    return messages

def create_tables():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("PRAGMA table_info(users)")
    columns = [column[1] for column in cursor.fetchall()]

    if "salt" not in columns:
        cursor.execute(
            "ALTER TABLE users ADD COLUMN salt TEXT NOT NULL DEFAULT ''"
        )

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS rooms (
            room_id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_name TEXT UNIQUE NOT NULL,
            created_by INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (created_by) REFERENCES users(user_id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            message_id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            message TEXT NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (room_id) REFERENCES rooms(room_id),
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
    """)
    
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS room_members (
            room_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (room_id, user_id),
            FOREIGN KEY (room_id) REFERENCES rooms(room_id),
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
    """)


    connection.commit()
    connection.close()


if __name__ == "__main__":
    create_tables()
    print("Database tables created successfully!")
