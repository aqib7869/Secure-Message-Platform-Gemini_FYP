# app/routes.py
from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for, current_app, abort, send_from_directory, send_file
from flask_login import login_required, current_user
from flask_socketio import emit, join_room
from app import db, socketio
from app.models import User, Message, Attachment, Group, GroupMember, Community, CommunityMember, Notification
from app.crypto import encrypt_message, decrypt_message
from app.file_handler import FileHandler
import os
import mimetypes
from datetime import datetime
from werkzeug.utils import secure_filename

main_bp = Blueprint('main', __name__)

@socketio.on('connect')
def handle_connect():
    """Handle socket connection"""
    if current_user.is_authenticated:
        join_room(f'user_{current_user.id}')
        current_user.ping()
        db.session.commit()
        emit('status', {'msg': 'Connected', 'user_id': current_user.id})

@socketio.on('disconnect')
def handle_disconnect():
    """Handle socket disconnection"""
    if current_user.is_authenticated:
        current_user.ping()
        db.session.commit()

def send_real_time_notification(user_id, notification_data):
    """Send real-time notification to user"""
    socketio.emit('new_notification', notification_data, room=f'user_{user_id}')

@main_bp.route('/')
def index():
    """Home page with proper error handling"""
    try:
        if current_user.is_authenticated:
            return redirect(url_for('main.inbox'))
        return render_template('index.html')
    except Exception as e:
        current_app.logger.error(f"Error in index route: {str(e)}")
        flash('Error loading page', 'error')
        return render_template('index.html')

@main_bp.route('/inbox')
@login_required
def inbox():
    """Inbox with improved error handling and real-time updates"""
    try:
        # Get messages for current user
        messages = Message.query.filter_by(receiver_id=current_user.id)\
            .order_by(Message.created_at.desc())\
            .all()
        
        # Format messages for template
        items = []
        for msg in messages:
            try:
                sender = User.query.get(msg.sender_id)
                if not sender:
                    continue
                    
                # Decrypt if encrypted
                body_content = ''
                if msg.is_encrypted and msg.encrypted_body:
                    try:
                        body_content = decrypt_message(msg.encrypted_body)
                    except Exception as e:
                        body_content = '[Encrypted content - decryption failed]'
                else:
                    body_content = msg.body or ''
                
                items.append({
                    'id': msg.id,
                    'sender_name': f"{sender.first_name} {sender.last_name}",
                    'sender_username': sender.username,
                    'subject': msg.subject or 'No Subject',
                    'body': body_content,
                    'is_encrypted': msg.is_encrypted,
                    'is_read': msg.is_read,
                    'created_at': msg.created_at,
                    'attachments': [{
                        'filename': att.filename,
                        'file_size': att.file_size
                    } for att in msg.attachments]
                })
            except Exception as e:
                current_app.logger.warning(f"Error processing message {msg.id}: {str(e)}")
                continue
        
        return render_template("inbox.html", items=items)
        
    except Exception as e:
        current_app.logger.error(f"Error in inbox route: {str(e)}")
        flash('Error loading inbox', 'error')
        return render_template("inbox.html", items=[])

@main_bp.route('/compose', methods=['GET', 'POST'])
@login_required
def compose():
    """Compose message with validation and real-time features"""
    if request.method == 'POST':
        try:
            receiver_username = request.form.get('receiver', '').strip()
            subject = request.form.get('subject', '').strip()
            body = request.form.get('body', '').strip()
            encrypt_message_flag = request.form.get('encrypt') == 'on'
            
            # Validation
            if not receiver_username:
                flash('Receiver is required', 'error')
                return render_template('compose.html')
            
            if not body:
                flash('Message body is required', 'error')
                return render_template('compose.html')
            
            # Find receiver
            receiver = User.query.filter_by(username=receiver_username).first()
            if not receiver:
                flash('User not found', 'error')
                return render_template('compose.html')
            
            if receiver.id == current_user.id:
                flash('Cannot send message to yourself', 'error')
                return render_template('compose.html')
            
            # Create message
            message = Message(
                sender_id=current_user.id,
                receiver_id=receiver.id,
                subject=subject,
                body=body if not encrypt_message_flag else '',
                encrypted_body=encrypt_message(body) if encrypt_message_flag else '',
                is_encrypted=encrypt_message_flag,
                created_at=datetime.utcnow()
            )
            
            db.session.add(message)
            db.session.flush()  # Get message ID for attachments
            
            # Handle file attachments
            if 'attachments' in request.files:
                files = request.files.getlist('attachments')
                for file in files:
                    if file and file.filename:
                        try:
                            # Validate file
                            is_valid, error_msg = FileHandler.validate_file(file)
                            if not is_valid:
                                flash(f'File validation failed: {error_msg}', 'warning')
                                continue
                            
                            # Save file securely
                            file_info = FileHandler.save_file(file, message.id)
                            
                            # Create attachment record
                            attachment = Attachment(
                                message_id=message.id,
                                filename=file_info['filename'],
                                file_path=file_info['file_path'],
                                file_size=file_info['size'],
                                file_type=file_info['mime_type']
                            )
                            db.session.add(attachment)
                        except Exception as e:
                            current_app.logger.error(f"Error saving attachment: {str(e)}")
                            flash(f'Error saving attachment: {file.filename}', 'warning')
                            continue
            
            # Create notification
            notification = Notification(
                user_id=receiver.id,
                title='New Message',
                content=f'You have a new message from {current_user.first_name} {current_user.last_name}',
                notification_type='message',
                related_id=message.id,
                related_type='message'
            )
            db.session.add(notification)
            
            db.session.commit()
            
            # Send real-time notification
            try:
                notification_data = {
                    'id': notification.id,
                    'title': notification.title,
                    'content': notification.content,
                    'type': notification.notification_type,
                    'created_at': notification.created_at.isoformat(),
                    'is_read': notification.is_read
                }
                send_real_time_notification(receiver.id, notification_data)
            except Exception as e:
                current_app.logger.error(f"Error sending real-time notification: {str(e)}")
            
            flash('Message sent successfully!', 'success')
            return redirect(url_for('main.inbox'))
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error sending message: {str(e)}")
            flash('Error sending message', 'error')
    
    return render_template('compose.html')

@main_bp.route('/message/<int:message_id>')
@login_required
def view_message(message_id):
    """View message with security checks"""
    try:
        message = Message.query.get_or_404(message_id)
        
        # Security check
        if message.receiver_id != current_user.id and message.sender_id != current_user.id:
            flash('Access denied', 'error')
            return redirect(url_for('main.inbox'))
        
        # Mark as read if receiver
        if message.receiver_id == current_user.id and not message.is_read:
            message.is_read = True
            db.session.commit()
        
        # Decrypt if encrypted
        if message.is_encrypted and message.encrypted_body:
            try:
                message.body = decrypt_message(message.encrypted_body)
            except Exception as e:
                current_app.logger.error(f"Error decrypting message {message_id}: {str(e)}")
                flash('Error decrypting message', 'error')
                message.body = '[Encrypted content - decryption failed]'
        elif not message.body:
            message.body = ''
        
        return render_template('view_message.html', message=message)
        
    except Exception as e:
        current_app.logger.error(f"Error viewing message {message_id}: {str(e)}")
        flash('Error loading message', 'error')
        return redirect(url_for('main.inbox'))

@main_bp.route('/message/<int:message_id>/delete', methods=['POST'])
@login_required
def delete_message(message_id):
    """Delete message with proper cleanup"""
    try:
        message = Message.query.get_or_404(message_id)
        
        # Security check
        if message.receiver_id != current_user.id and message.sender_id != current_user.id:
            flash('Access denied', 'error')
            return redirect(url_for('main.inbox'))
        
        # Delete attachments
        for attachment in message.attachments:
            try:
                if os.path.exists(attachment.file_path):
                    os.remove(attachment.file_path)
            except Exception as e:
                current_app.logger.warning(f"Error deleting attachment file: {str(e)}")
        
        db.session.delete(message)
        db.session.commit()
        flash('Message deleted successfully', 'success')
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error deleting message {message_id}: {str(e)}")
        flash('Error deleting message', 'error')
    
    return redirect(url_for('main.inbox'))

@main_bp.route('/search')
@login_required
def search():
    """Search with error handling"""
    try:
        query = request.args.get('q', '').strip()
        if not query:
            return redirect(url_for('main.inbox'))
        
        # Search in messages
        messages = Message.query.filter(
            (Message.receiver_id == current_user.id) | (Message.sender_id == current_user.id),
            (Message.subject.contains(query)) | (Message.body.contains(query))
        ).order_by(Message.created_at.desc()).all()
        
        # Format results
        results = []
        for msg in messages:
            try:
                sender = User.query.get(msg.sender_id)
                receiver = User.query.get(msg.receiver_id)
                
                if not sender or not receiver:
                    continue
                
                # Decrypt if needed for preview
                body_preview = msg.body or ''
                if msg.is_encrypted and msg.encrypted_body:
                    try:
                        body_preview = decrypt_message(msg.encrypted_body)
                    except:
                        body_preview = '[Encrypted content]'
                
                results.append({
                    'id': msg.id,
                    'type': 'message',
                    'sender': f"{sender.first_name} {sender.last_name}",
                    'receiver': f"{receiver.first_name} {receiver.last_name}",
                    'subject': msg.subject or 'No Subject',
                    'preview': (body_preview[:100] + '...') if body_preview and len(body_preview) > 100 else body_preview,
                    'created_at': msg.created_at
                })
            except Exception as e:
                current_app.logger.warning(f"Error processing search result: {str(e)}")
                continue
        
        return render_template('search.html', results=results, query=query)
        
    except Exception as e:
        current_app.logger.error(f"Error in search: {str(e)}")
        flash('Error performing search', 'error')
        return render_template('search.html', results=[], query=query)

@main_bp.route('/api/users/search')
@login_required
def search_users():
    """API endpoint for user search"""
    try:
        query = request.args.get('q', '').strip()
        if len(query) < 2:
            return jsonify([])
        
        users = User.query.filter(
            (User.username.contains(query)) | 
            (User.first_name.contains(query)) | 
            (User.last_name.contains(query))
        ).filter(User.id != current_user.id, User.is_active == True).limit(10).all()
        
        results = [{
            'id': user.id,
            'username': user.username,
            'name': f"{user.first_name} {user.last_name}",
            'email': user.email
        } for user in users]
        
        return jsonify(results)
        
    except Exception as e:
        current_app.logger.error(f"Error in user search: {str(e)}")
        return jsonify([]), 500

@main_bp.route('/api/notifications')
@login_required
def get_notifications():
    """Get notifications for current user"""
    try:
        notifications = Notification.query.filter_by(
            user_id=current_user.id, 
            is_read=False
        ).order_by(Notification.created_at.desc()).limit(10).all()
        
        notification_data = []
        for notification in notifications:
            notification_data.append({
                'id': notification.id,
                'title': notification.title,
                'content': notification.content,
                'type': notification.notification_type,
                'created_at': notification.created_at.isoformat(),
                'is_read': notification.is_read
            })
        
        return jsonify(notification_data)
        
    except Exception as e:
        current_app.logger.error(f"Error loading notifications: {str(e)}")
        return jsonify([])

@main_bp.route('/api/notifications/mark_read/<int:notification_id>', methods=['POST'])
@login_required
def mark_notification_read(notification_id):
    """Mark notification as read"""
    try:
        notification = Notification.query.get_or_404(notification_id)
        
        if notification.user_id != current_user.id:
            return jsonify({'error': 'Unauthorized'}), 403
        
        notification.is_read = True
        db.session.commit()
        
        return jsonify({'success': True})
    
    except Exception as e:
        current_app.logger.error(f"Error marking notification read: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@main_bp.route('/uploads/<path:filename>')
@login_required
def uploaded_file(filename):
    """Serve uploaded files with security checks"""
    try:
        # Basic security check
        if '..' in filename or filename.startswith('/'):
            abort(404)
            
        return send_from_directory(current_app.config['UPLOAD_FOLDER'], filename)
    except Exception as e:
        current_app.logger.error(f"Error serving file {filename}: {str(e)}")
        abort(404)

@main_bp.route('/file/preview/<int:attachment_id>')
@login_required
def preview_file(attachment_id):
    """Preview file inline with authorization"""
    try:
        attachment = Attachment.query.get_or_404(attachment_id)
        message = Message.query.get_or_404(attachment.message_id)
        
        # Authorization check
        if message.receiver_id != current_user.id and message.sender_id != current_user.id:
            abort(403)
        
        # Check if file exists
        if not os.path.exists(attachment.file_path):
            abort(404)
        
        # Get MIME type
        mime_type = mimetypes.guess_type(attachment.file_path)[0] or 'application/octet-stream'
        
        # Only allow preview for supported types
        previewable_types = {
            'image/jpeg', 'image/png', 'image/gif', 'image/webp',
            'application/pdf', 'text/plain', 'text/html'
        }
        
        if mime_type not in previewable_types:
            abort(415)  # Unsupported Media Type
        
        return send_file(
            attachment.file_path,
            mimetype=mime_type,
            as_attachment=False,
            download_name=attachment.filename
        )
        
    except Exception as e:
        current_app.logger.error(f"Error previewing file {attachment_id}: {str(e)}")
        abort(500)

@main_bp.route('/file/download/<int:attachment_id>')
@login_required
def download_file(attachment_id):
    """Download file with authorization"""
    try:
        attachment = Attachment.query.get_or_404(attachment_id)
        message = Message.query.get_or_404(attachment.message_id)
        
        # Authorization check
        if message.receiver_id != current_user.id and message.sender_id != current_user.id:
            abort(403)
        
        # Check if file exists
        if not os.path.exists(attachment.file_path):
            abort(404)
        
        # Get MIME type
        mime_type = mimetypes.guess_type(attachment.file_path)[0] or 'application/octet-stream'
        
        return send_file(
            attachment.file_path,
            mimetype=mime_type,
            as_attachment=True,
            download_name=attachment.filename
        )
        
    except Exception as e:
        current_app.logger.error(f"Error downloading file {attachment_id}: {str(e)}")
        abort(500)