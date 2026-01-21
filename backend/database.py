import sqlite3
from datetime import datetime

DB_PATH = '../privatellm.db'

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    # Create customers table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id TEXT UNIQUE NOT NULL,
            customer_name TEXT NOT NULL,
            encryption_key_provided BOOLEAN DEFAULT FALSE,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Create messages table with customer_id
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id TEXT NOT NULL DEFAULT 'demo-customer',
            user_message_encrypted TEXT NOT NULL,
            llm_response_encrypted TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
        )
    ''')

    # Create audit_log table with customer_id
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id TEXT NOT NULL DEFAULT 'demo-customer',
            action TEXT NOT NULL,
            details TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
        )
    ''')

    # Create default demo customer if not exists
    cursor.execute('''
        INSERT OR IGNORE INTO customers (customer_id, customer_name, encryption_key_provided)
        VALUES ('demo-customer', 'Demo Customer', FALSE)
    ''')

    conn.commit()
    conn.close()
    print("Database initialized successfully")

def create_customer(customer_id, customer_name, encryption_key_provided=False):
    """Create a new customer record"""
    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute('''
            INSERT INTO customers (customer_id, customer_name, encryption_key_provided)
            VALUES (?, ?, ?)
        ''', (customer_id, customer_name, encryption_key_provided))

        conn.commit()
        print(f"Customer created: {customer_id}")
        return True
    except sqlite3.IntegrityError:
        # Customer already exists
        print(f"Customer already exists: {customer_id}")
        return False
    finally:
        conn.close()

def get_customer(customer_id):
    """Get customer information"""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute('SELECT * FROM customers WHERE customer_id = ?', (customer_id,))
    row = cursor.fetchone()

    conn.close()

    if row:
        return {
            'id': row['id'],
            'customer_id': row['customer_id'],
            'customer_name': row['customer_name'],
            'encryption_key_provided': row['encryption_key_provided'],
            'created_at': row['created_at']
        }
    return None

def save_message(customer_id, user_message_encrypted, llm_response_encrypted):
    """Save message for a specific customer"""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute('''
        INSERT INTO messages (customer_id, user_message_encrypted, llm_response_encrypted)
        VALUES (?, ?, ?)
    ''', (customer_id, user_message_encrypted, llm_response_encrypted))

    message_id = cursor.lastrowid
    conn.commit()
    conn.close()

    return message_id

def get_all_messages(customer_id):
    """Get all messages for a specific customer"""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        'SELECT * FROM messages WHERE customer_id = ? ORDER BY timestamp ASC',
        (customer_id,)
    )
    rows = cursor.fetchall()

    messages = []
    for row in rows:
        messages.append({
            'id': row['id'],
            'customer_id': row['customer_id'],
            'user_message_encrypted': row['user_message_encrypted'],
            'llm_response_encrypted': row['llm_response_encrypted'],
            'timestamp': row['timestamp']
        })

    conn.close()
    return messages

def add_audit_log(customer_id, action, details=''):
    """Add audit log entry for a specific customer"""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute('''
        INSERT INTO audit_log (customer_id, action, details)
        VALUES (?, ?, ?)
    ''', (customer_id, action, details))

    conn.commit()
    conn.close()

def get_audit_logs(customer_id):
    """Get audit logs for a specific customer"""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        'SELECT * FROM audit_log WHERE customer_id = ? ORDER BY timestamp DESC LIMIT 100',
        (customer_id,)
    )
    rows = cursor.fetchall()

    logs = []
    for row in rows:
        logs.append({
            'id': row['id'],
            'customer_id': row['customer_id'],
            'action': row['action'],
            'details': row['details'],
            'timestamp': row['timestamp']
        })

    conn.close()
    return logs
