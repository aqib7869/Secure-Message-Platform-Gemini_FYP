# fix_database.py
import os
import sqlite3
from pathlib import Path

def fix_database_issue():
    print("🔧 Fixing database issues...")
    
    # Try multiple database locations
    database_locations = [
        'secure_messenger.db',  # Direct in project root
        'instance/secure_messenger.db',  # In instance folder
        'app/secure_messenger.db',  # In app folder
        'database.db'  # Simple name
    ]
    
    for db_path in database_locations:
        try:
            # Create the database file
            conn = sqlite3.connect(db_path)
            conn.close()
            print(f"✅ Successfully created database: {db_path}")
            
            # Update .env file with this path
            update_env_file(db_path)
            return db_path
            
        except Exception as e:
            print(f"❌ Failed to create {db_path}: {e}")
            continue
    
    # Last resort - use in-memory database for testing
    print("⚠️ Using in-memory database as fallback")
    update_env_file('sqlite:///:memory:')
    return ':memory:'

def update_env_file(db_path):
    """Update the .env file with the working database path"""
    env_content = f"""SECRET_KEY=your-super-secret-key-change-in-production-12345
DATABASE_URL=sqlite:///{db_path}
GEMINI_API_KEY=your-gemini-api-key-here-optional
FLASK_ENV=development
"""
    
    with open('.env', 'w') as f:
        f.write(env_content)
    print(f"✅ Updated .env with database path: {db_path}")

def create_test_data():
    """Create some test data if needed"""
    try:
        conn = sqlite3.connect('secure_messenger.db')
        cursor = conn.cursor()
        
        # Create a simple users table for testing
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Insert a test user
        cursor.execute('''
            INSERT OR IGNORE INTO users (username, email, password_hash)
            VALUES (?, ?, ?)
        ''', ('admin', 'admin@example.com', 'test_hash'))
        
        conn.commit()
        conn.close()
        print("✅ Created test database structure")
        
    except Exception as e:
        print(f"⚠️ Could not create test data: {e}")

if __name__ == '__main__':
    fix_database_issue()
    create_test_data()
    print("\n🎉 Database fix complete! Try running the application again.")