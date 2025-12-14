# run.py
import os
import sys
from app import create_app
from app.util import create_simple_avatar
from config import Config

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Set environment variables
os.environ.setdefault('FLASK_ENV', 'development')

# Fix Windows console encoding
if sys.platform == "win32":
    try:
        # Enable UTF-8 encoding for Windows console
        sys.stdout.reconfigure(encoding='utf-8')
    except:
        pass

app = create_app(Config)

def print_ascii_safe(message):
    """Print messages that are safe for Windows console"""
    # Replace Unicode characters with ASCII equivalents
    safe_message = (
        message
        .replace('✅', '[OK]')
        .replace('🚀', '>>>')
        .replace('📍', '->')
        .replace('💡', '->')
        .replace('🔐', '->')
        .replace('🤖', '->')
        .replace('📋', '->')
        .replace('🎉', '>>>')
        .replace('⚠️', '[!]')
        .replace('❌', '[X]')
    )
    print(safe_message)

if __name__ == '__main__':
    print_ascii_safe(">>> Starting Secure Messenger...")
    print_ascii_safe("-> Access: http://localhost:5000")
    print_ascii_safe("-> Admin: http://localhost:5000/admin")
    print_ascii_safe("-> Login: http://localhost:5000/auth/login")
    print_ascii_safe("-> AI Features: Template-based (Add GEMINI_API_KEY to .env for AI)")
    
    print("\nEnhanced Features:")
    features = [
        "Encrypted Messaging with File Attachments",
        "Communities & Groups with File Sharing", 
        "AI Email Composer",
        "User Profiles",
        "Admin Dashboard",
        "Spam Detection",
        "Responsive Design",
        "File Uploads (Documents: 150MB, Videos: 1GB)"
    ]
    
    for feature in features:
        print_ascii_safe(f"   [OK] {feature}")
    
    # Ensure upload directories exist
    upload_dirs = [
        'uploads/avatars',
        'uploads/documents', 
        'uploads/videos'
    ]
    
    for dir_path in upload_dirs:
        try:
            os.makedirs(dir_path, exist_ok=True)
            print_ascii_safe(f"[OK] Created directory: {dir_path}")
        except Exception as e:
            print(f"[!] Failed to create directory {dir_path}: {e}")
    
    # Create default avatar images directory
    avatars_dir = 'app/static/images/avatars'
    try:
        os.makedirs(avatars_dir, exist_ok=True)
        
        # Generate default avatars
        result = create_simple_avatar()
        if result:
            print_ascii_safe(f"[OK] Default avatars created in {avatars_dir}")
        else:
            print(f"[!] Failed to create default avatars")
            
    except Exception as e:
        print(f"[!] Error creating avatar directory: {e}")
    
    print_ascii_safe("\n>>> All systems ready! Starting server...")
    
    try:
        app.run(
            host='0.0.0.0', 
            port=5000, 
            debug=True
        )
    except Exception as e:
        print(f"[X] Failed to start server: {e}")
        sys.exit(1)