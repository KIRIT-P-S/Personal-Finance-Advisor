"""
Database initialization and management for Personal Finance Advisor
"""

import sqlite3
import os
from datetime import datetime
from werkzeug.security import generate_password_hash

DATABASE_FILE = 'finance_advisor.db'

def initialize_database():
    """Initialize the database with all required tables and sample data"""
    
    # Remove existing database for fresh start (optional)
    if os.path.exists(DATABASE_FILE):
        os.remove(DATABASE_FILE)
    
    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()
    
    # Create all tables
    create_tables(cursor)
    
    # Insert sample data
    insert_sample_data(cursor)
    
    conn.commit()
    conn.close()
    
    print("Database initialized successfully!")

def create_tables(cursor):
    """Create all required tables"""
    
    # Users table
    cursor.execute('''
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'student',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            full_name TEXT,
            phone TEXT,
            age INTEGER,
            occupation TEXT
        )
    ''')
    
    # Budgets table
    cursor.execute('''
        CREATE TABLE budgets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            income REAL NOT NULL,
            expenses REAL NOT NULL,
            savings REAL NOT NULL,
            category TEXT,
            month INTEGER,
            year INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Investments table
    cursor.execute('''
        CREATE TABLE investments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            symbol TEXT NOT NULL,
            name TEXT NOT NULL,
            quantity REAL NOT NULL,
            purchase_price REAL NOT NULL,
            current_price REAL,
            value REAL NOT NULL,
            investment_type TEXT DEFAULT 'stock',
            purchase_date DATE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Tax records table
    cursor.execute('''
        CREATE TABLE tax_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            financial_year TEXT NOT NULL,
            income REAL NOT NULL,
            tax_paid REAL DEFAULT 0,
            deductions REAL DEFAULT 0,
            tax_liability REAL,
            regime TEXT DEFAULT 'new',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Chat history table
    cursor.execute('''
        CREATE TABLE chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            message TEXT NOT NULL,
            response TEXT NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            session_id TEXT,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Emergency funds table
    cursor.execute('''
        CREATE TABLE emergency_funds (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            target_amount REAL NOT NULL,
            current_amount REAL DEFAULT 0,
            monthly_contribution REAL,
            target_months INTEGER DEFAULT 6,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Financial goals table
    cursor.execute('''
        CREATE TABLE financial_goals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            goal_name TEXT NOT NULL,
            target_amount REAL NOT NULL,
            current_amount REAL DEFAULT 0,
            target_date DATE,
            goal_type TEXT,
            priority TEXT DEFAULT 'medium',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Market watchlist table
    cursor.execute('''
        CREATE TABLE watchlist (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            symbol TEXT NOT NULL,
            added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')

def insert_sample_data(cursor):
    """Insert sample data for testing"""
    
    # Sample users
    sample_users = [
        ('john_student', 'john@email.com', 'student', 'John Doe', '9876543210', 22, 'Student'),
        ('alice_pro', 'alice@email.com', 'professional', 'Alice Johnson', '9876543211', 28, 'Software Engineer'),
        ('bob_investor', 'bob@email.com', 'professional', 'Bob Smith', '9876543212', 35, 'Investment Manager')
    ]
    
    for username, email, role, full_name, phone, age, occupation in sample_users:
        password_hash = generate_password_hash('password123')
        cursor.execute('''
            INSERT INTO users (username, email, password, role, full_name, phone, age, occupation)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (username, email, password_hash, role, full_name, phone, age, occupation))
    
    # Sample budget data
    cursor.execute('''
        INSERT INTO budgets (user_id, income, expenses, savings, category, month, year)
        VALUES (1, 25000, 18000, 7000, 'student', 12, 2024)
    ''')
    
    cursor.execute('''
        INSERT INTO budgets (user_id, income, expenses, savings, category, month, year)
        VALUES (2, 85000, 55000, 30000, 'professional', 12, 2024)
    ''')
    
    # Sample investments
    sample_investments = [
        (2, 'RELIANCE.NS', 'Reliance Industries Limited', 10, 2500.0, 2500.0 * 10, 'stock', '2024-01-15'),
        (2, 'TCS.NS', 'Tata Consultancy Services', 5, 3200.0, 3200.0 * 5, 'stock', '2024-02-20'),
        (3, 'INFY.NS', 'Infosys Limited', 15, 1800.0, 1800.0 * 15, 'stock', '2024-01-10'),
        (1, 'NIFTYBEES.NS', 'Nippon India ETF Nifty BeES', 100, 180.0, 180.0 * 100, 'etf', '2024-03-01')
    ]
    
    for user_id, symbol, name, quantity, price, value, inv_type, date in sample_investments:
        cursor.execute('''
            INSERT INTO investments (user_id, symbol, name, quantity, purchase_price, value, investment_type, purchase_date)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (user_id, symbol, name, quantity, price, value, inv_type, date))
    
    # Sample emergency funds
    cursor.execute('''
        INSERT INTO emergency_funds (user_id, target_amount, current_amount, monthly_contribution, target_months)
        VALUES (1, 150000, 25000, 5000, 6)
    ''')
    
    cursor.execute('''
        INSERT INTO emergency_funds (user_id, target_amount, current_amount, monthly_contribution, target_months)
        VALUES (2, 330000, 180000, 15000, 6)
    ''')
    
    print("Sample data inserted successfully!")

if __name__ == '__main__':
    initialize_database()
