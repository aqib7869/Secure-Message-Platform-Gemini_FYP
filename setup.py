import os
import subprocess
import sys

def run_command(command):
    """Run a shell command and return success status"""
    try:
        result = subprocess.run(command, shell=True, check=True, 
                              capture_output=True, text=True)
        print(f"✓ {command}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ {command}")
        print(f"  Error: {e.stderr}")
        return False

def setup_project():
    """Setup the complete project environment"""
    
    print("🚀 Setting up Secure Messenger...")
    
    # Create necessary directories
    directories = [
        'instance',
        'instance/uploads',
        'instance/uploads/avatars', 
        'instance/uploads/covers',
        'migrations',
        'tests'
    ]
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        print(f"✓ Created directory: {directory}")
    
    # Install requirements
    print("\n📦 Installing dependencies...")
    if not run_command(f"{sys.executable} -m pip install -r requirements.txt"):
        print("Failed to install dependencies. Please check your Python environment.")
        return False
    
    # Initialize database
    print("\n🗄️ Initializing database...")
    if not run_command(f"{sys.executable} -m flask db init"):
        print("Warning: Database initialization failed, but continuing...")
    
    if not run_command(f"{sys.executable} -m flask db migrate -m 'Initial migration'"):
        print("Warning: Database migration failed, but continuing...")
    
    if not run_command(f"{sys.executable} -m flask db upgrade"):
        print("Warning: Database upgrade failed, but continuing...")
    
    # Create .env file if it doesn't exist
    env_file = '.env'
    if not os.path.exists(env_file):
        with open(env_file, 'w') as f:
            f.write("""# Flask Configuration
FLASK_ENV=development
SECRET_KEY=dev-secret-key-change-in-production

# Database
DATABASE_URL=sqlite:///instance/secure.db

# Email Configuration
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password

# AI APIs
GEMINI_API_KEY=your-gemini-api-key-here
OPENAI_API_KEY=your-openai-api-key-here

# Encryption
ENCRYPTION_KEY=default-encryption-key-32-chars
""")
        print("✓ Created .env file - Please update with your actual API keys")
    
    print("\n✅ Setup completed successfully!")
    print("\n🎯 Next steps:")
    print("1. Update .env file with your actual API keys and email configuration")
    print("2. Run: python run.py")
    print("3. Access the application at: http://localhost:5000")
    print("\n📚 For production deployment:")
    print("   - Change SECRET_KEY in .env")
    print("   - Set FLASK_ENV=production") 
    print("   - Use PostgreSQL instead of SQLite")
    print("   - Set up a proper WSGI server like Gunicorn")

if __name__ == "__main__":
    setup_project()