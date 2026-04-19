"""
Create demo user account for testing the enhanced app
Run this once before launching the enhanced app
"""

import sqlite3
import hashlib
from datetime import datetime

def hash_password(password):
    """Hash password using SHA-256."""
    return hashlib.sha256(password.encode()).hexdigest()

def init_database():
    """Initialize SQLite database for users and analysis history."""
    db_path = "pneumonia_users.db"
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    
    # Create users table
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT,
            role TEXT DEFAULT 'user',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_login TIMESTAMP
        )
    ''')
    
    # Create analysis history table
    c.execute('''
        CREATE TABLE IF NOT EXISTS analysis_history (
            id INTEGER PRIMARY KEY,
            user_id INTEGER NOT NULL,
            filename TEXT,
            mse_score REAL,
            ssim_score REAL,
            hybrid_score REAL,
            risk_level TEXT,
            analysis_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            image_hash TEXT,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    conn.commit()
    conn.close()

def create_demo_user():
    """Create demo user account."""
    db_path = "pneumonia_users.db"
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    
    # Demo user details
    username = "demo"
    email = "demo@example.com"
    password_hash = hash_password("demo123")
    full_name = "Demo User"
    role = "user"
    
    try:
        # Try to insert demo user
        c.execute('''
            INSERT INTO users (username, email, password_hash, full_name, role)
            VALUES (?, ?, ?, ?, ?)
        ''', (username, email, password_hash, full_name, role))
        
        conn.commit()
        print("✅ Demo user created successfully!")
        print("")
        print("Demo Account Credentials:")
        print("  Email: demo@example.com")
        print("  Password: demo123")
        print("")
        print("You can now login with these credentials or create your own account!")
        
    except sqlite3.IntegrityError:
        print("✅ Demo user already exists!")
        print("")
        print("Demo Account Credentials:")
        print("  Email: demo@example.com")
        print("  Password: demo123")
    finally:
        conn.close()

if __name__ == "__main__":
    print("🔧 Setting up database...")
    init_database()
    print("✅ Database initialized!")
    print("")
    
    print("👤 Creating demo user account...")
    create_demo_user()
