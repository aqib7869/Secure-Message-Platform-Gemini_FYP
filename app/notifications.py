# app/notifications.py
from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from flask_socketio import SocketIO, emit, join_room, leave_room
from app import db
from app.models import Message, User
import json

notifications_bp = Blueprint('notifications', __name__)
socketio = None

def init_socketio(app):
    """Initialize SocketIO"""
    global socketio
    socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')
    
    @socketio.on('connect')
    def on_connect():
        if current_user.is_authenticated:
            join_room(f'user_{current_user.id}')
            emit('status', {'msg': f'User {current_user.username} connected'})
    
    @socketio.on('disconnect')
    def on_disconnect():
        if current_user.is_authenticated:
            leave_room(f'user_{current_user.id}')
    
    return socketio

def send_notification(user_id, notification_data):
    """Send real-time notification to user"""
    if socketio:
        socketio.emit('new_notification', notification_data, room=f'user_{user_id}')

@notifications_bp.route('/api/notifications/unread')
@login_required
def get_unread_notifications():
    """Get unread message count"""
    try:
        unread_count = Message.query.filter_by(
            receiver_id=current_user.id,
            is_read=False
        ).count()
        
        recent_messages = Message.query.filter_by(
            receiver_id=current_user.id,
            is_read=False
        ).order_by(Message.created_at.desc()).limit(5).all()
        
        notifications = []
        for msg in recent_messages:
            sender = User.query.get(msg.sender_id)
            if sender:
                notifications.append({
                    'id': msg.id,
                    'message': f'New message from {sender.first_name} {sender.last_name}',
                    'sender': f'{sender.first_name} {sender.last_name}',
                    'subject': msg.subject or 'No Subject',
                    'time': msg.created_at.strftime('%H:%M'),
                    'timestamp': msg.created_at.isoformat(),
                    'has_attachments': msg.attachments.count() > 0
                })
        
        return jsonify({
            'unread_count': unread_count,
            'notifications': notifications
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@notifications_bp.route('/api/notifications/mark_read/<int:message_id>', methods=['POST'])
@login_required
def mark_notification_read(message_id):
    """Mark notification as read"""
    try:
        message = Message.query.get_or_404(message_id)
        
        if message.receiver_id != current_user.id:
            return jsonify({'error': 'Unauthorized'}), 403
        
        message.is_read = True
        db.session.commit()
        
        return jsonify({'success': True})
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500