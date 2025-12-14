# app/crypto.py
import base64
import os
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from flask import current_app

def generate_key_from_password(password: str, salt: bytes = None) -> tuple:
    """Generate encryption key from password using PBKDF2"""
    if salt is None:
        salt = os.urandom(16)
    
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=100000,
    )
    key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
    return key, salt

def encrypt_message(message: str, password: str = None) -> str:
    """Encrypt a message"""
    try:
        if password is None:
            # Use app secret key as default password
            password = current_app.config['SECRET_KEY']
        
        key, salt = generate_key_from_password(password)
        fernet = Fernet(key)
        
        encrypted_data = fernet.encrypt(message.encode())
        
        # Combine salt and encrypted data
        result = base64.urlsafe_b64encode(salt + encrypted_data).decode()
        return result
        
    except Exception as e:
        current_app.logger.error(f"Encryption error: {str(e)}")
        raise

def decrypt_message(encrypted_message: str, password: str = None) -> str:
    """Decrypt a message"""
    try:
        if password is None:
            password = current_app.config['SECRET_KEY']
        
        # Decode the base64 message
        data = base64.urlsafe_b64decode(encrypted_message.encode())
        
        # Extract salt and encrypted data
        salt = data[:16]
        encrypted_data = data[16:]
        
        # Regenerate key
        key, _ = generate_key_from_password(password, salt)
        fernet = Fernet(key)
        
        decrypted_data = fernet.decrypt(encrypted_data)
        return decrypted_data.decode()
        
    except Exception as e:
        current_app.logger.error(f"Decryption error: {str(e)}")
        raise

def generate_key() -> str:
    """Generate a random encryption key"""
    return Fernet.generate_key().decode()

# Initialize with app context
def init_crypto(app):
    """Initialize crypto with app context"""
    global current_app
    current_app = app