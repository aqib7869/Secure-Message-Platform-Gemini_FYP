# app/file_handler.py
import os
import mimetypes
from flask import current_app, abort, send_file, jsonify
from werkzeug.utils import secure_filename
from datetime import datetime

# Optional imports
try:
    from PIL import Image
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

try:
    import magic
    HAS_MAGIC = True
except ImportError:
    HAS_MAGIC = False

class FileHandler:
    ALLOWED_EXTENSIONS = {
        'images': {'png', 'jpg', 'jpeg', 'gif', 'webp'},
        'videos': {'mp4', 'avi', 'mov', 'wmv', 'flv', 'webm'},
        'documents': {'pdf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'txt'}
    }
    
    MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB
    
    @staticmethod
    def validate_file(file):
        """Validate file type and size"""
        if not file or not file.filename:
            return False, "No file selected"
        
        # Check file size
        file.seek(0, os.SEEK_END)
        size = file.tell()
        file.seek(0)
        
        if size > FileHandler.MAX_FILE_SIZE:
            return False, f"File too large. Max size: {FileHandler.MAX_FILE_SIZE // (1024*1024)}MB"
        
        # Check file extension
        filename = file.filename.lower()
        ext = filename.rsplit('.', 1)[1] if '.' in filename else ''
        
        all_extensions = set()
        for exts in FileHandler.ALLOWED_EXTENSIONS.values():
            all_extensions.update(exts)
        
        if ext not in all_extensions:
            return False, f"File type not allowed: {ext}"
        
        # Validate MIME type if magic is available
        if HAS_MAGIC:
            try:
                mime = magic.from_buffer(file.read(1024), mime=True)
                file.seek(0)
                
                if not FileHandler._is_safe_mime_type(mime):
                    return False, "Invalid file type detected"
            except:
                pass  # Continue if magic fails
        else:
            # Fallback: use mimetypes module
            mime_type, _ = mimetypes.guess_type(filename)
            if mime_type and not FileHandler._is_safe_mime_type(mime_type):
                return False, "Invalid file type detected"
        
        return True, "Valid file"
    
    @staticmethod
    def _is_safe_mime_type(mime):
        """Check if MIME type is safe"""
        safe_mimes = {
            'image/jpeg', 'image/png', 'image/gif', 'image/webp',
            'video/mp4', 'video/avi', 'video/quicktime', 'video/x-msvideo',
            'application/pdf', 'application/msword', 
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            'application/vnd.ms-excel',
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'text/plain', 'text/html'
        }
        return mime in safe_mimes
    
    @staticmethod
    def save_file(file, message_id):
        """Save file securely"""
        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
        name, ext = os.path.splitext(filename)
        secure_name = f"{name}_{timestamp}{ext}"
        
        # Determine file category
        ext_lower = ext[1:].lower()
        category = 'documents'
        for cat, exts in FileHandler.ALLOWED_EXTENSIONS.items():
            if ext_lower in exts:
                category = cat
                break
        
        # Create file path
        upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'attachments', category)
        os.makedirs(upload_dir, exist_ok=True)
        
        file_path = os.path.join(upload_dir, secure_name)
        file.save(file_path)
        
        return {
            'filename': filename,
            'secure_filename': secure_name,
            'file_path': file_path,
            'category': category,
            'size': os.path.getsize(file_path),
            'mime_type': mimetypes.guess_type(file_path)[0]
        }
    
    @staticmethod
    def get_file_info(attachment):
        """Get file display information"""
        ext = attachment.filename.rsplit('.', 1)[1].lower() if '.' in attachment.filename else ''
        
        # Determine previewable types
        previewable_exts = {'jpg', 'jpeg', 'png', 'gif', 'webp', 'pdf', 'txt', 'html'}
        
        info = {
            'id': attachment.id,
            'filename': attachment.filename,
            'size': attachment.file_size,
            'type': attachment.file_type,
            'extension': ext,
            'is_image': ext in FileHandler.ALLOWED_EXTENSIONS['images'],
            'is_video': ext in FileHandler.ALLOWED_EXTENSIONS['videos'],
            'is_document': ext in FileHandler.ALLOWED_EXTENSIONS['documents'],
            'download_url': f'/file/download/{attachment.id}',
            'preview_url': f'/file/preview/{attachment.id}' if ext in previewable_exts else None
        }
        
        return info