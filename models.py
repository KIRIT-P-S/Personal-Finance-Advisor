import sqlite3
from werkzeug.security import generate_password_hash
from datetime import datetime
import os

DATABASE_URL = 'finance_advisor.db'

def get_db_connection():
    """Get database connection"""
    conn = sqlite3.connect(DATABASE_URL)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize database with all required tables"""
    conn = get_db_connection()
    
    # Create users table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'student',
            full_name TEXT,
            phone TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create budgets table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS budgets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            income REAL,
            expenses REAL,
            savings REAL,
            month INTEGER,
            year INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Create investments table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS investments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            symbol TEXT,
            name TEXT,
            quantity REAL,
            purchase_price REAL,
            value REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Create chat history table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            message TEXT,
            response TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Create emergency funds table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS emergency_funds (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            target_amount REAL,
            current_amount REAL,
            monthly_contribution REAL,
            target_months INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Create tax records table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS tax_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            financial_year TEXT,
            income REAL,
            tax_paid REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    conn.commit()
    conn.close()

def create_user(username, email, password, role='student', full_name=None, phone=None):
    """Create a new user with complete profile information"""
    conn = get_db_connection()
    try:
        # Hash the password
        hashed_password = generate_password_hash(password)
        
        # Insert user with all provided information
        cursor = conn.execute('''
            INSERT INTO users (username, email, password, role, full_name, phone, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (username, email, hashed_password, role, full_name, phone, datetime.now()))
        
        conn.commit()
        user_id = cursor.lastrowid
        return user_id
        
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()

def get_user(username):
    """Get user by username"""
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
    conn.close()
    return user

def save_budget(user_id, income, expenses, savings, month=None, year=None):
    """Save budget data for user"""
    if not month:
        month = datetime.now().month
    if not year:
        year = datetime.now().year
        
    conn = get_db_connection()
    conn.execute('''
        INSERT OR REPLACE INTO budgets (user_id, income, expenses, savings, month, year)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (user_id, income, expenses, savings, month, year))
    conn.commit()
    conn.close()

def get_budget(user_id):
    """Get latest budget for user"""
    conn = get_db_connection()
    budget = conn.execute('''
        SELECT * FROM budgets 
        WHERE user_id = ? 
        ORDER BY year DESC, month DESC 
        LIMIT 1
    ''', (user_id,)).fetchone()
    conn.close()
    return budget

def save_investment(user_id, symbol, name, quantity, purchase_price, value):
    """Save investment for user"""
    conn = get_db_connection()
    conn.execute('''
        INSERT INTO investments (user_id, symbol, name, quantity, purchase_price, value)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (user_id, symbol, name, quantity, purchase_price, value))
    conn.commit()
    conn.close()

def get_investments(user_id):
    """Get all investments for user"""
    conn = get_db_connection()
    investments = conn.execute('''
        SELECT * FROM investments WHERE user_id = ?
    ''', (user_id,)).fetchall()
    conn.close()
    return investments

def save_chat_message(user_id, message, response):
    """Save chat message and response"""
    conn = get_db_connection()
    conn.execute('''
        INSERT INTO chat_history (user_id, message, response)
        VALUES (?, ?, ?)
    ''', (user_id, message, response))
    conn.commit()
    conn.close()

def get_chat_history(user_id, limit=10):
    """Get chat history for user"""
    conn = get_db_connection()
    history = conn.execute('''
        SELECT * FROM chat_history 
        WHERE user_id = ? 
        ORDER BY timestamp DESC 
        LIMIT ?
    ''', (user_id, limit)).fetchall()
    conn.close()
    return history
