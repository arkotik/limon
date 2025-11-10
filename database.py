import sqlite3
import uuid
from datetime import datetime
from contextlib import contextmanager
import bcrypt

DATABASE_NAME = 'limon.db'


@contextmanager
def get_db_connection():
    """Context manager for database connections"""
    conn = sqlite3.connect(DATABASE_NAME)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()


def init_database():
    """Initialize the database with all required tables"""
    with get_db_connection() as conn:
        cursor = conn.cursor()

        # Create source (device) table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS source (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                auth_token_hash TEXT NOT NULL,
                last_activity TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Create user table for Telegram integration
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER UNIQUE NOT NULL,
                username TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Create device-user relation table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS device_user (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_id TEXT NOT NULL,
                user_id INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (device_id) REFERENCES source (id) ON DELETE CASCADE,
                FOREIGN KEY (user_id) REFERENCES user (id) ON DELETE CASCADE,
                UNIQUE(device_id, user_id)
            )
        ''')

        # Create indexes for better performance
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_source_last_activity ON source(last_activity)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_device_user_device ON device_user(device_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_device_user_user ON device_user(user_id)')


def hash_token(token):
    """Hash an authentication token using bcrypt"""
    return bcrypt.hashpw(token.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')


def verify_token(token, token_hash):
    """Verify a token against its hash"""
    return bcrypt.checkpw(token.encode('utf-8'), token_hash.encode('utf-8'))


def generate_device_credentials():
    """Generate new device ID and auth token"""
    device_id = str(uuid.uuid4())
    auth_token = str(uuid.uuid4())
    return device_id, auth_token


# Device CRUD operations
def create_device(name, user_id=None):
    """Create a new device and return id and plain token"""
    device_id, auth_token = generate_device_credentials()
    token_hash = hash_token(auth_token)

    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO source (id, name, auth_token_hash) VALUES (?, ?, ?)',
            (device_id, name, token_hash)
        )

        # If user_id is provided, create the relation
        if user_id:
            cursor.execute(
                'INSERT INTO device_user (device_id, user_id) VALUES (?, ?)',
                (device_id, user_id)
            )

    return device_id, auth_token


def get_device(device_id):
    """Get device by ID"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM source WHERE id = ?', (device_id,))
        return cursor.fetchone()


def get_all_devices():
    """Get all devices"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM source ORDER BY created_at DESC')
        return cursor.fetchall()


def get_devices_by_user(user_id):
    """Get all devices for a specific user"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT s.* FROM source s
            JOIN device_user du ON s.id = du.device_id
            WHERE du.user_id = ?
            ORDER BY s.created_at DESC
        ''', (user_id,))
        return cursor.fetchall()


def update_device_name(device_id, new_name):
    """Update device name"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            'UPDATE source SET name = ? WHERE id = ?',
            (new_name, device_id)
        )
        return cursor.rowcount > 0


def update_device_activity(device_id):
    """Update device last activity timestamp"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            'UPDATE source SET last_activity = ? WHERE id = ?',
            (datetime.now(), device_id)
        )
        return cursor.rowcount > 0


def regenerate_device_token(device_id):
    """Regenerate device auth token and return the new plain token"""
    _, new_token = generate_device_credentials()
    token_hash = hash_token(new_token)

    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            'UPDATE source SET auth_token_hash = ? WHERE id = ?',
            (token_hash, device_id)
        )
        if cursor.rowcount == 0:
            return None

    return new_token


def delete_device(device_id):
    """Delete a device"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('DELETE FROM source WHERE id = ?', (device_id,))
        return cursor.rowcount > 0


def verify_device_token(device_id, token):
    """Verify device token against stored hash"""
    device = get_device(device_id)
    if not device:
        return False
    return verify_token(token, device['auth_token_hash'])


# User CRUD operations
def create_user(telegram_id, username=None):
    """Create a new user or return existing user"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute(
                'INSERT INTO user (telegram_id, username) VALUES (?, ?)',
                (telegram_id, username)
            )
            return cursor.lastrowid
        except sqlite3.IntegrityError:
            # User already exists, return their ID
            cursor.execute('SELECT id FROM user WHERE telegram_id = ?', (telegram_id,))
            return cursor.fetchone()['id']


def get_user_by_telegram_id(telegram_id):
    """Get user by Telegram ID"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM user WHERE telegram_id = ?', (telegram_id,))
        return cursor.fetchone()


def get_users_for_device(device_id):
    """Get all users associated with a device"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT u.* FROM user u
            JOIN device_user du ON u.id = du.user_id
            WHERE du.device_id = ?
        ''', (device_id,))
        return cursor.fetchall()


def get_inactive_devices(minutes=1):
    """Get devices that have been inactive for more than specified minutes"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT s.*, GROUP_CONCAT(du.user_id) as user_ids
            FROM source s
            LEFT JOIN device_user du ON s.id = du.device_id
            WHERE s.last_activity IS NOT NULL
            AND datetime(s.last_activity) < datetime('now', '-' || ? || ' minutes')
            GROUP BY s.id
        ''', (minutes,))
        return cursor.fetchall()


if __name__ == '__main__':
    # Initialize database when run directly
    init_database()
    print("Database initialized successfully!")
