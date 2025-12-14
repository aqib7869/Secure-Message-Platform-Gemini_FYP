# app/admin.py
from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for
from flask_login import login_required, current_user
from app import db
from app.models import User, Message, Community, Group
from datetime import datetime, timedelta
import random
import traceback
import logging
from functools import wraps

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

def admin_required(f):
    """Decorator to require admin access"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            flash('Admin access required', 'error')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated_function

def handle_admin_errors(f):
    """Decorator to handle errors in admin routes"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        try:
            return f(*args, **kwargs)
        except Exception as e:
            error_msg = f"An error occurred: {str(e)}"
            flash(error_msg, 'error')
            # Log the full traceback for debugging
            print(f"Admin error in {f.__name__}: {traceback.format_exc()}")
            return redirect(request.referrer or url_for('admin.dashboard'))
    return decorated_function

@admin_bp.route('/')
@login_required
@admin_required
@handle_admin_errors
def dashboard():
    """Admin dashboard with statistics"""
    # User statistics
    total_users = User.query.count()
    new_users_today = User.query.filter(
        User.created_at >= datetime.utcnow().date()
    ).count()
    active_users = User.query.filter_by(is_active=True).count()
    
    # Message statistics
    total_messages = Message.query.count()
    messages_today = Message.query.filter(
        Message.created_at >= datetime.utcnow().date()
    ).count()
    encrypted_messages = Message.query.filter_by(is_encrypted=True).count()
    
    # Community statistics
    total_communities = Community.query.count()
    total_groups = Group.query.count()
    
    # Recent activity
    recent_users = User.query.order_by(User.created_at.desc()).limit(5).all()
    recent_messages = Message.query.order_by(Message.created_at.desc()).limit(10).all()
    
    # System health
    db_size = "N/A"  # Could be implemented with specific database queries
    
    return render_template('admin/dashboard.html',
                         total_users=total_users,
                         new_users_today=new_users_today,
                         active_users=active_users,
                         total_messages=total_messages,
                         messages_today=messages_today,
                         encrypted_messages=encrypted_messages,
                         total_communities=total_communities,
                         total_groups=total_groups,
                         recent_users=recent_users,
                         recent_messages=recent_messages,
                         db_size=db_size)

@admin_bp.route('/users')
@login_required
@admin_required
@handle_admin_errors
def users():
    """User management"""
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '')
    
    query = User.query
    
    if search:
        query = query.filter(
            (User.username.contains(search)) |
            (User.email.contains(search)) |
            (User.first_name.contains(search)) |
            (User.last_name.contains(search))
        )
    
    users = query.order_by(User.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    
    return render_template('admin/users.html', users=users, search=search)

@admin_bp.route('/users/<int:user_id>/toggle', methods=['POST'])
@login_required
@admin_required
@handle_admin_errors
def toggle_user(user_id):
    """Toggle user active status"""
    if user_id == current_user.id:
        flash('Cannot modify your own account', 'error')
        return redirect(url_for('admin.users'))
    
    user = User.query.get_or_404(user_id)
    user.is_active = not user.is_active
    db.session.commit()
    
    status = "activated" if user.is_active else "deactivated"
    flash(f'User {user.username} {status}', 'success')
    return redirect(url_for('admin.users'))

@admin_bp.route('/users/<int:user_id>/make_admin', methods=['POST'])
@login_required
@admin_required
@handle_admin_errors
def make_admin(user_id):
    """Make user an admin"""
    if user_id == current_user.id:
        flash('Cannot modify your own account', 'error')
        return redirect(url_for('admin.users'))
    
    user = User.query.get_or_404(user_id)
    user.is_admin = True
    db.session.commit()
    
    flash(f'User {user.username} is now an admin', 'success')
    return redirect(url_for('admin.users'))

@admin_bp.route('/users/<int:user_id>/delete', methods=['POST'])
@login_required
@admin_required
@handle_admin_errors
def delete_user(user_id):
    """Delete user account"""
    if user_id == current_user.id:
        flash('Cannot delete your own account', 'error')
        return redirect(url_for('admin.users'))
    
    user = User.query.get_or_404(user_id)
    
    try:
        # In a real application, you might want to anonymize data instead of deleting
        db.session.delete(user)
        db.session.commit()
        flash(f'User {user.username} deleted successfully', 'success')
    except Exception as e:
        db.session.rollback()
        flash('Error deleting user', 'error')
    
    return redirect(url_for('admin.users'))

@admin_bp.route('/communities')
@login_required
@admin_required
@handle_admin_errors
def communities():
    """Community management"""
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '')
    
    query = Community.query
    
    if search:
        query = query.filter(Community.name.contains(search))
    
    communities = query.order_by(Community.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    
    return render_template('admin/communities.html', communities=communities, search=search)

@admin_bp.route('/communities/<int:community_id>/delete', methods=['POST'])
@login_required
@admin_required
@handle_admin_errors
def delete_community(community_id):
    """Delete community"""
    community = Community.query.get_or_404(community_id)
    
    try:
        db.session.delete(community)
        db.session.commit()
        flash(f'Community {community.name} deleted successfully', 'success')
    except Exception as e:
        db.session.rollback()
        flash('Error deleting community', 'error')
    
    return redirect(url_for('admin.communities'))

@admin_bp.route('/messages')
@login_required
@admin_required
@handle_admin_errors
def messages():
    """Message management"""
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '')
    
    query = Message.query
    
    if search:
        query = query.filter(
            (Message.subject.contains(search)) |
            (Message.body.contains(search))
        )
    
    messages = query.order_by(Message.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    
    return render_template('admin/messages.html', messages=messages, search=search)

@admin_bp.route('/messages/<int:message_id>/delete', methods=['POST'])
@login_required
@admin_required
@handle_admin_errors
def delete_message(message_id):
    """Delete message (admin override)"""
    message = Message.query.get_or_404(message_id)
    
    try:
        db.session.delete(message)
        db.session.commit()
        flash('Message deleted successfully', 'success')
    except Exception as e:
        db.session.rollback()
        flash('Error deleting message', 'error')
    
    return redirect(url_for('admin.messages'))

@admin_bp.route('/analytics')
@login_required
@admin_required
@handle_admin_errors
def analytics():
    """Advanced analytics"""
    # User growth (last 30 days)
    days = 30
    user_data = []
    message_data = []
    
    for i in range(days):
        date = datetime.utcnow().date() - timedelta(days=days - i - 1)
        
        users_count = User.query.filter(
            db.func.date(User.created_at) == date
        ).count()
        
        messages_count = Message.query.filter(
            db.func.date(Message.created_at) == date
        ).count()
        
        user_data.append(users_count)
        message_data.append(messages_count)
    
    # Platform statistics
    total_encrypted = Message.query.filter_by(is_encrypted=True).count()
    total_regular = Message.query.filter_by(is_encrypted=False).count()
    total_messages = total_encrypted + total_regular
    encryption_ratio = (total_encrypted / total_messages * 100) if total_messages > 0 else 0
    
    return render_template('admin/analytics.html',
                         user_data=user_data,
                         message_data=message_data,
                         total_encrypted=total_encrypted,
                         total_regular=total_regular,
                         encryption_ratio=encryption_ratio)

@admin_bp.route('/api/analytics')
@login_required
@admin_required
@handle_admin_errors
def analytics_api():
    """API endpoint for analytics data"""
    time_range = request.args.get('range', '30days')
    
    # Calculate date range based on time_range parameter
    end_date = datetime.utcnow()
    if time_range == '7days':
        start_date = end_date - timedelta(days=7)
    elif time_range == '90days':
        start_date = end_date - timedelta(days=90)
    elif time_range == '1year':
        start_date = end_date - timedelta(days=365)
    else:  # 30days default
        start_date = end_date - timedelta(days=30)
    
    # Get analytics data
    metrics = get_analytics_metrics(start_date, end_date)
    charts = get_chart_data(start_date, end_date)
    heatmap = generate_heatmap_data(start_date, end_date)
    detailed_stats = get_detailed_stats(start_date, end_date)
    
    return jsonify({
        'metrics': metrics,
        'charts': charts,
        'heatmap': heatmap,
        'detailedStats': detailed_stats
    })

def get_analytics_metrics(start_date, end_date):
    """Get key metrics for the analytics dashboard"""
    total_users = User.query.count()
    new_users = User.query.filter(User.created_at >= start_date).count()
    total_messages = Message.query.filter(Message.created_at >= start_date).count()
    active_communities = Community.query.filter(Community.created_at >= start_date).count()
    
    # Calculate growth percentages (simplified)
    previous_users = User.query.filter(User.created_at < start_date).count()
    user_growth = (new_users / max(previous_users, 1)) * 100 if previous_users > 0 else 100
    
    # These would be calculated from previous period data in a real application
    message_growth = 8.3
    community_growth = 15.2
    
    # Encryption rate
    encrypted_count = Message.query.filter_by(is_encrypted=True).filter(Message.created_at >= start_date).count()
    encryption_rate = (encrypted_count / max(total_messages, 1)) * 100
    
    return {
        'totalUsers': total_users,
        'userGrowth': round(user_growth, 1),
        'totalMessages': total_messages,
        'messageGrowth': message_growth,
        'activeCommunities': active_communities,
        'communityGrowth': community_growth,
        'encryptionRate': round(encryption_rate, 1)
    }

def get_chart_data(start_date, end_date):
    """Generate chart data for the analytics dashboard"""
    # Generate sample data - in production, this would query the database
    days = (end_date - start_date).days
    labels = [f"Day {i+1}" for i in range(min(days, 30))]  # Limit to 30 days max
    
    # Generate realistic sample data
    users_data = []
    messages_data = []
    
    base_users = 10
    base_messages = 50
    
    for i in range(min(days, 30)):
        # Simulate growth trend with some randomness
        user_growth = base_users + (i * 2) + random.randint(-5, 5)
        message_growth = base_messages + (i * 8) + random.randint(-20, 20)
        
        users_data.append(max(user_growth, 0))
        messages_data.append(max(message_growth, 0))
    
    return {
        'growth': {
            'labels': labels,
            'users': users_data,
            'messages': messages_data
        },
        'messageTypes': {
            'encrypted': random.randint(5000, 10000),
            'regular': random.randint(8000, 15000),
            'group': random.randint(2000, 5000),
            'community': random.randint(1000, 3000)
        },
        'featureUsage': {
            'aiWriter': random.randint(300, 600),
            'groups': random.randint(600, 1000),
            'communities': random.randint(400, 800),
            'fileShare': random.randint(200, 500),
            'search': random.randint(800, 1500)
        }
    }

def generate_heatmap_data(start_date, end_date):
    """Generate heatmap data for activity visualization"""
    # Generate sample heatmap data (52 weeks x 7 days)
    heatmap = []
    for week in range(52):
        week_data = []
        for day in range(7):
            # Generate realistic activity pattern (more activity on weekdays)
            if day in [0, 6]:  # Weekend
                intensity = random.choices([0, 1, 2], weights=[0.3, 0.5, 0.2])[0]
            else:  # Weekday
                intensity = random.choices([1, 2, 3, 4], weights=[0.2, 0.3, 0.3, 0.2])[0]
            week_data.append(intensity)
        heatmap.append(week_data)
    return heatmap

def get_detailed_stats(start_date, end_date):
    """Get detailed statistics for the analytics dashboard"""
    total_encrypted = Message.query.filter_by(is_encrypted=True).filter(Message.created_at >= start_date).count()
    total_regular = Message.query.filter_by(is_encrypted=False).filter(Message.created_at >= start_date).count()
    total_messages = total_encrypted + total_regular
    
    encryption_ratio = (total_encrypted / max(total_messages, 1)) * 100
    avg_messages = total_messages / max(User.query.count(), 1)
    
    # Calculate active users (users who sent messages in the period)
    active_users = db.session.query(Message.sender_id).filter(
        Message.created_at >= start_date
    ).distinct().count()
    
    total_user_count = User.query.count()
    active_rate = (active_users / max(total_user_count, 1)) * 100
    
    # Simplified retention calculation (in real app, this would be more complex)
    retention = 72.5  # This would be calculated from user activity patterns
    
    return {
        'encrypted': total_encrypted,
        'regular': total_regular,
        'encryptionRatio': round(encryption_ratio, 1),
        'avgMessages': round(avg_messages, 1),
        'activeRate': round(active_rate, 1),
        'retention': retention
    }

@admin_bp.route('/system-health')
@login_required
@admin_required
@handle_admin_errors
def system_health():
    """System health monitoring"""
    # Database health
    db_health = "Healthy"
    try:
        db.session.execute("SELECT 1")
    except Exception as e:
        db_health = "Unhealthy"
    
    # User statistics for health monitoring
    total_users = User.query.count()
    active_today = User.query.filter(
        User.last_login >= datetime.utcnow().date()
    ).count()
    
    # Message statistics
    messages_today = Message.query.filter(
        Message.created_at >= datetime.utcnow().date()
    ).count()
    
    # System metrics (these would come from system monitoring in production)
    system_metrics = {
        'database': db_health,
        'server_uptime': '99.9%',
        'response_time': '120ms',
        'error_rate': '0.2%'
    }
    
    return render_template('admin/system_health.html',
                         total_users=total_users,
                         active_today=active_today,
                         messages_today=messages_today,
                         system_metrics=system_metrics)

@admin_bp.route('/api/system-stats')
@login_required
@admin_required
@handle_admin_errors
def system_stats_api():
    """API endpoint for real-time system statistics"""
    # Real-time statistics
    active_sessions = random.randint(50, 200)  # This would be tracked in production
    memory_usage = random.randint(60, 90)  # Simulated memory usage percentage
    cpu_usage = random.randint(20, 80)  # Simulated CPU usage percentage
    
    return jsonify({
        'activeSessions': active_sessions,
        'memoryUsage': memory_usage,
        'cpuUsage': cpu_usage,
        'timestamp': datetime.utcnow().isoformat()
    })