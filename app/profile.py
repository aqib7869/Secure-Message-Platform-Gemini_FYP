# app/profile.py
from flask import Blueprint, render_template, request, flash, redirect, url_for, current_app, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import User
import os
from werkzeug.utils import secure_filename

profile_bp = Blueprint('profile', __name__)

def allowed_file(filename, allowed_extensions):
    """Check if file extension is allowed"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in allowed_extensions

@profile_bp.route('/profile')
@login_required
def profile():
    """User profile page"""
    return render_template('profile.html', user=current_user)

@profile_bp.route('/profile/edit', methods=['GET', 'POST'])
@login_required
def edit_profile():
    """Edit user profile"""
    if request.method == 'POST':
        try:
            current_user.first_name = request.form.get('first_name', current_user.first_name)
            current_user.last_name = request.form.get('last_name', current_user.last_name)
            current_user.bio = request.form.get('bio', current_user.bio)
            
            # Handle profile picture upload
            if 'profile_picture' in request.files:
                file = request.files['profile_picture']
                if file and file.filename:
                    if allowed_file(file.filename, {'png', 'jpg', 'jpeg', 'gif'}):
                        # Secure filename and add user ID to avoid conflicts
                        filename = secure_filename(file.filename)
                        name, ext = os.path.splitext(filename)
                        filename = f"user_{current_user.id}_{name}{ext}"
                        
                        file_path = os.path.join(
                            current_app.config['UPLOAD_FOLDER'],
                            'avatars',
                            filename
                        )
                        
                        # Create directory if it doesn't exist
                        os.makedirs(os.path.dirname(file_path), exist_ok=True)
                        
                        # Save file
                        file.save(file_path)
                        current_user.profile_picture = filename
                    else:
                        flash('Invalid file type. Please upload an image (PNG, JPG, JPEG, GIF).', 'error')
            
            db.session.commit()
            flash('Profile updated successfully!', 'success')
            return redirect(url_for('profile.profile'))
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error updating profile: {str(e)}")
            flash('Error updating profile', 'error')
    
    return render_template('edit_profile.html', user=current_user)

@profile_bp.route('/profile/change-password', methods=['POST'])
@login_required
def change_password():
    """Change user password"""
    current_password = request.form.get('current_password')
    new_password = request.form.get('new_password')
    confirm_password = request.form.get('confirm_password')
    
    if not current_user.check_password(current_password):
        flash('Current password is incorrect', 'error')
        return redirect(url_for('profile.edit_profile'))
    
    if new_password != confirm_password:
        flash('New passwords do not match', 'error')
        return redirect(url_for('profile.edit_profile'))
    
    if len(new_password) < 8:
        flash('Password must be at least 8 characters long', 'error')
        return redirect(url_for('profile.edit_profile'))
    
    try:
        current_user.set_password(new_password)
        db.session.commit()
        flash('Password changed successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error changing password: {str(e)}")
        flash('Error changing password', 'error')
    
    return redirect(url_for('profile.edit_profile'))

@profile_bp.route('/profile/delete-account', methods=['POST'])
@login_required
def delete_account():
    """Delete user account"""
    password = request.form.get('password')
    
    if not current_user.check_password(password):
        flash('Password is incorrect', 'error')
        return redirect(url_for('profile.edit_profile'))
    
    try:
        # In a production app, you might want to anonymize data instead of deleting
        db.session.delete(current_user)
        db.session.commit()
        flash('Your account has been deleted', 'info')
        return redirect(url_for('main.index'))
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error deleting account: {str(e)}")
        flash('Error deleting account', 'error')
        return redirect(url_for('profile.edit_profile'))

@profile_bp.route('/user/<username>')
@login_required
def view_user(username):
    """View another user's public profile"""
    user = User.query.filter_by(username=username).first_or_404()
    
    # Only show public information
    public_info = {
        'username': user.username,
        'first_name': user.first_name,
        'last_name': user.last_name,
        'profile_picture': user.profile_picture,
        'bio': user.bio,
        'joined_date': user.created_at.strftime('%B %Y')
    }
    
    return render_template('view_user.html', user=public_info)

@profile_bp.route('/api/profile/stats')
@login_required
def profile_stats():
    """Get user statistics for profile page"""
    try:
        from app.models import Message, CommunityMember, GroupMember
        
        sent_messages = Message.query.filter_by(sender_id=current_user.id).count()
        received_messages = Message.query.filter_by(receiver_id=current_user.id).count()
        communities = CommunityMember.query.filter_by(user_id=current_user.id).count()
        groups = GroupMember.query.filter_by(user_id=current_user.id).count()
        
        return jsonify({
            'sent_messages': sent_messages,
            'received_messages': received_messages,
            'communities': communities,
            'groups': groups
        })
    except Exception as e:
        current_app.logger.error(f"Error loading profile stats: {str(e)}")
        return jsonify({
            'sent_messages': 0,
            'received_messages': 0,
            'communities': 0,
            'groups': 0
        })