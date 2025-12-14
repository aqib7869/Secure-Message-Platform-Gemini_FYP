# app/util.py
import re
import os
from datetime import datetime
from flask import current_app
from urllib.parse import urlparse

def validate_email(email):
    """Validate email format"""
    if not email or not isinstance(email, str):
        return False
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def validate_username(username):
    """Validate username format"""
    if not username or not isinstance(username, str):
        return False
    pattern = r'^[a-zA-Z0-9_]{3,30}$'
    return re.match(pattern, username) is not None

def validate_password_strength(password):
    """Validate password strength"""
    if not password or not isinstance(password, str):
        return False, "Password must be a string"
    
    if len(password) < 8:
        return False, "Password must be at least 8 characters long"
    
    if not re.search(r'[A-Z]', password):
        return False, "Password must contain at least one uppercase letter"
    
    if not re.search(r'[a-z]', password):
        return False, "Password must contain at least one lowercase letter"
    
    if not re.search(r'[0-9]', password):
        return False, "Password must contain at least one number"
    
    return True, "Password is strong"

def format_timestamp(timestamp):
    """Format timestamp for display"""
    if not timestamp:
        return "Unknown"
    
    try:
        now = datetime.utcnow()
        diff = now - timestamp
        
        if diff.days == 0:
            if diff.seconds < 60:
                return "Just now"
            elif diff.seconds < 3600:
                minutes = diff.seconds // 60
                return f"{minutes}m ago"
            else:
                hours = diff.seconds // 3600
                return f"{hours}h ago"
        elif diff.days == 1:
            return "Yesterday"
        elif diff.days < 7:
            return f"{diff.days}d ago"
        else:
            return timestamp.strftime("%b %d, %Y")
    except Exception:
        return "Unknown"

def sanitize_filename(filename):
    """Sanitize filename to prevent path traversal"""
    if not filename or not isinstance(filename, str):
        return "file"
    
    # Remove path components
    filename = os.path.basename(filename)
    
    # Remove disallowed characters
    filename = re.sub(r'[^\w\s.-]', '', filename)
    
    # Ensure filename is not empty
    if not filename:
        filename = 'file'
    
    return filename

def get_file_extension(filename):
    """Get file extension from filename"""
    if not filename:
        return ""
    return os.path.splitext(filename)[1].lower().lstrip('.')

def is_allowed_file(filename, allowed_extensions):
    """Check if file extension is allowed"""
    if not filename:
        return False
    return '.' in filename and get_file_extension(filename) in allowed_extensions

def get_file_type_category(filename):
    """Categorize file type for display"""
    extension = get_file_extension(filename)
    
    image_extensions = {'jpg', 'jpeg', 'png', 'gif', 'bmp', 'webp'}
    document_extensions = {'pdf', 'doc', 'docx', 'txt', 'rtf', 'odt'}
    video_extensions = {'mp4', 'avi', 'mov', 'wmv', 'flv', 'webm'}
    audio_extensions = {'mp3', 'wav', 'ogg', 'flac', 'aac'}
    
    if extension in image_extensions:
        return 'image'
    elif extension in document_extensions:
        return 'document'
    elif extension in video_extensions:
        return 'video'
    elif extension in audio_extensions:
        return 'audio'
    else:
        return 'other'

def truncate_text(text, max_length=100):
    """Truncate text to specified length"""
    if not text:
        return ""
    
    if len(text) <= max_length:
        return text
    
    truncated = text[:max_length].rsplit(' ', 1)[0]
    return truncated + '...' if truncated else text[:max_length] + '...'

def detect_spam(content):
    """Basic spam detection"""
    if not content:
        return False
        
    spam_indicators = [
        r'\b(?:free|money|cash|prize|winner|lottery|click here)\b',
        r'\b(?:urgent|important|alert|warning)\b',
        r'\b(?:buy now|limited time|special offer)\b',
        r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+',
        r'\b[\w\.-]+@[\w\.-]+\.\w+\b'  # Multiple email addresses
    ]
    
    content_lower = content.lower()
    spam_score = 0
    
    for pattern in spam_indicators:
        try:
            matches = re.findall(pattern, content_lower, re.IGNORECASE)
            spam_score += len(matches)
        except Exception:
            continue
    
    return spam_score > 2  # Consider as spam if score > 2

def generate_unique_filename(original_filename, user_id=None):
    """Generate unique filename to avoid conflicts"""
    if not original_filename:
        original_filename = "file"
        
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    name, ext = os.path.splitext(sanitize_filename(original_filename))
    
    if user_id:
        return f"user_{user_id}_{name}_{timestamp}{ext}"
    else:
        return f"{name}_{timestamp}{ext}"

def clean_html_content(html_content):
    """Basic HTML content cleaning"""
    if not html_content:
        return ""
    
    # Remove potentially dangerous tags
    dangerous_tags = ['script', 'iframe', 'object', 'embed']
    
    for tag in dangerous_tags:
        try:
            html_content = re.sub(f'<{tag}[^>]*>.*?</{tag}>', '', html_content, flags=re.IGNORECASE | re.DOTALL)
            html_content = re.sub(f'<{tag}[^>]*>', '', html_content, flags=re.IGNORECASE)
        except Exception:
            continue
    
    return html_content

def format_plural(count, singular, plural=None):
    """Format plural words"""
    if plural is None:
        plural = singular + 's'
    
    if not isinstance(count, (int, float)):
        count = 0
    
    return singular if count == 1 else plural

def format_file_size(size_bytes):
    """Format file size in human readable format"""
    if not size_bytes or size_bytes == 0:
        return "0 B"
    
    try:
        size_bytes = int(size_bytes)
        size_names = ["B", "KB", "MB", "GB", "TB"]
        i = 0
        while size_bytes >= 1024 and i < len(size_names) - 1:
            size_bytes /= 1024.0
            i += 1
        return f"{size_bytes:.1f} {size_names[i]}"
    except (ValueError, TypeError):
        return "Unknown"

def get_file_info(file_path):
    """Get file information including size and type"""
    if not file_path or not os.path.exists(file_path):
        return {'size': 0, 'type': 'unknown', 'exists': False}
    
    try:
        stat_info = os.stat(file_path)
        file_size = stat_info.st_size
        file_type = get_file_type_category(file_path)
        
        return {
            'size': file_size,
            'formatted_size': format_file_size(file_size),
            'type': file_type,
            'exists': True
        }
    except Exception:
        return {'size': 0, 'type': 'unknown', 'exists': False}

def create_simple_avatar():
    """Create default avatar images"""
    try:
        # Create avatars directory
        avatars_dir = 'app/static/images/avatars'
        os.makedirs(avatars_dir, exist_ok=True)
        
        # Try to use Pillow if available
        try:
            from PIL import Image, ImageDraw
            
            # Create a simple default avatar using Pillow
            img = Image.new('RGB', (100, 100), color='lightgray')
            draw = ImageDraw.Draw(img)
            
            # Add a simple border and some design
            draw.rectangle([0, 0, 99, 99], outline='darkgray', width=2)
            
            # Add a simple user icon shape (circle)
            draw.ellipse([25, 25, 75, 75], outline='darkgray', width=2)
            
            # Save as default avatar
            avatar_path = os.path.join(avatars_dir, 'default_avatar.png')
            img.save(avatar_path)
            
            print(f"[OK] Created default avatar at {avatar_path}")
            return True
            
        except ImportError:
            # Pillow not available, create a placeholder
            print("[!] Pillow not available, using placeholder avatar")
            avatar_path = os.path.join(avatars_dir, 'default_avatar.png')
            with open(avatar_path, 'wb') as f:
                # Create minimal PNG header (1x1 transparent pixel)
                f.write(b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\rIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00\x05\x00\x00\x00\x00IEND\xaeB`\x82')
            return True
        
    except Exception as e:
        print(f"[!] Error creating avatar: {e}")
        # Fallback: create empty placeholder file
        try:
            avatars_dir = 'app/static/images/avatars'
            os.makedirs(avatars_dir, exist_ok=True)
            avatar_path = os.path.join(avatars_dir, 'default_avatar.png')
            with open(avatar_path, 'w') as f:
                f.write('')  # Empty file as placeholder
            print("[OK] Created placeholder avatar file (fallback)")
            return True
        except Exception as fallback_error:
            print(f"[X] Failed to create avatar placeholder: {fallback_error}")
            return False