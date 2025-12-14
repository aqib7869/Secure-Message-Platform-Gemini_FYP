#!/usr/bin/env python3
"""
Test script to verify admin panel functionality
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import create_app, db
from app.models import User, Message, Community
from config import Config
from sqlalchemy import text

def test_admin_access():
    """Test admin panel access and functionality"""
    app = create_app(Config)
    
    with app.app_context():
        try:
            # Test database connection
            print("[OK] Testing database connection...")
            from sqlalchemy import text
            db.session.execute(text("SELECT 1"))
            print("[OK] Database connection successful")
            
            # Check if admin user exists
            print("[OK] Checking admin user...")
            admin_user = User.query.filter_by(username='admin').first()
            if admin_user:
                print(f"[OK] Admin user found: {admin_user.username} (ID: {admin_user.id})")
                print(f"  - Is Admin: {admin_user.is_admin}")
                print(f"  - Is Active: {admin_user.is_active}")
            else:
                print("[WARNING] No admin user found")
            
            # Test basic queries
            print("[OK] Testing basic queries...")
            user_count = User.query.count()
            message_count = Message.query.count()
            community_count = Community.query.count()
            
            print(f"  - Total Users: {user_count}")
            print(f"  - Total Messages: {message_count}")
            print(f"  - Total Communities: {community_count}")
            
            # Test admin routes (import check)
            print("[OK] Testing admin module import...")
            from app.admin import admin_bp
            print(f"[OK] Admin blueprint loaded: {admin_bp.name}")
            
            print("\n[SUCCESS] All admin tests passed!")
            return True
            
        except Exception as e:
            print(f"[ERROR] Error during admin test: {str(e)}")
            return False

if __name__ == "__main__":
    success = test_admin_access()
    sys.exit(0 if success else 1)