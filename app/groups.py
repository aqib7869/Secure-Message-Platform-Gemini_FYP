# app/groups.py
from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for, current_app
from flask_login import login_required, current_user
from app import db
from app.models import Group, GroupMember, GroupMessage, User
from datetime import datetime

groups_bp = Blueprint('groups', __name__)

@groups_bp.route('/groups')
@login_required
def groups():
    """List all groups user is member of"""
    user_groups = GroupMember.query.filter_by(user_id=current_user.id).all()
    group_ids = [gm.group_id for gm in user_groups]
    
    groups = Group.query.filter(Group.id.in_(group_ids)).all() if group_ids else []
    public_groups = Group.query.filter_by(is_public=True).filter(Group.id.notin_(group_ids)).all() if group_ids else Group.query.filter_by(is_public=True).all()
    
    return render_template('groups.html', 
                         user_groups=groups, 
                         public_groups=public_groups)

@groups_bp.route('/groups/create', methods=['POST'])
@login_required
def create_group():
    """Create a new group"""
    name = request.form.get('name')
    description = request.form.get('description')
    is_public = request.form.get('is_public') == 'on'
    
    if not name:
        flash('Group name is required', 'error')
        return redirect(url_for('groups.groups'))
    
    try:
        group = Group(
            name=name,
            description=description,
            created_by=current_user.id,
            is_public=is_public
        )
        db.session.add(group)
        db.session.flush()  # Get group ID
        
        # Add creator as admin member
        member = GroupMember(
            group_id=group.id,
            user_id=current_user.id,
            is_admin=True
        )
        db.session.add(member)
        
        db.session.commit()
        flash(f'Group "{name}" created successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error creating group: {str(e)}")
        flash('Error creating group', 'error')
    
    return redirect(url_for('groups.groups'))

@groups_bp.route('/groups/<int:group_id>')
@login_required
def group_detail(group_id):
    """Group detail page with messages"""
    group = Group.query.get_or_404(group_id)
    
    # Check if user is member
    membership = GroupMember.query.filter_by(
        group_id=group_id, 
        user_id=current_user.id
    ).first()
    
    if not membership and not group.is_public:
        flash('You are not a member of this group', 'error')
        return redirect(url_for('groups.groups'))
    
    # Get group messages
    messages = GroupMessage.query.filter_by(group_id=group_id)\
        .order_by(GroupMessage.created_at.asc())\
        .all()
    
    # Get group members
    members = GroupMember.query.filter_by(group_id=group_id).all()
    
    return render_template('group_detail.html',
                         group=group,
                         messages=messages,
                         members=members,
                         is_member=bool(membership),
                         is_admin=membership.is_admin if membership else False)

@groups_bp.route('/groups/<int:group_id>/join', methods=['POST'])
@login_required
def join_group(group_id):
    """Join a group"""
    group = Group.query.get_or_404(group_id)
    
    if not group.is_public:
        flash('This group is private', 'error')
        return redirect(url_for('groups.groups'))
    
    # Check if already member
    existing_member = GroupMember.query.filter_by(
        group_id=group_id,
        user_id=current_user.id
    ).first()
    
    if existing_member:
        flash('You are already a member of this group', 'info')
        return redirect(url_for('groups.group_detail', group_id=group_id))
    
    try:
        member = GroupMember(
            group_id=group_id,
            user_id=current_user.id,
            is_admin=False
        )
        db.session.add(member)
        db.session.commit()
        flash(f'You have joined "{group.name}"', 'success')
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error joining group: {str(e)}")
        flash('Error joining group', 'error')
    
    return redirect(url_for('groups.group_detail', group_id=group_id))

@groups_bp.route('/groups/<int:group_id>/leave', methods=['POST'])
@login_required
def leave_group(group_id):
    """Leave a group"""
    membership = GroupMember.query.filter_by(
        group_id=group_id,
        user_id=current_user.id
    ).first_or_404()
    
    # Prevent group owner from leaving? Or transfer ownership?
    group = Group.query.get(group_id)
    
    try:
        db.session.delete(membership)
        
        # If no members left, delete the group
        remaining_members = GroupMember.query.filter_by(group_id=group_id).count()
        if remaining_members == 0:
            db.session.delete(group)
            flash('Group deleted as no members remain', 'info')
        else:
            flash(f'You have left "{group.name}"', 'success')
        
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error leaving group: {str(e)}")
        flash('Error leaving group', 'error')
    
    return redirect(url_for('groups.groups'))

@groups_bp.route('/groups/<int:group_id>/message', methods=['POST'])
@login_required
def send_group_message(group_id):
    """Send message to group"""
    message_text = request.form.get('message')
    
    if not message_text:
        flash('Message cannot be empty', 'error')
        return redirect(url_for('groups.group_detail', group_id=group_id))
    
    # Check if user is member
    membership = GroupMember.query.filter_by(
        group_id=group_id,
        user_id=current_user.id
    ).first()
    
    if not membership:
        flash('You are not a member of this group', 'error')
        return redirect(url_for('groups.groups'))
    
    try:
        group_message = GroupMessage(
            group_id=group_id,
            sender_id=current_user.id,
            message=message_text,
            created_at=datetime.utcnow()
        )
        db.session.add(group_message)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error sending group message: {str(e)}")
        flash('Error sending message', 'error')
    
    return redirect(url_for('groups.group_detail', group_id=group_id))

@groups_bp.route('/groups/<int:group_id>/members')
@login_required
def group_members(group_id):
    """Get group members"""
    group = Group.query.get_or_404(group_id)
    
    # Check if user is member
    membership = GroupMember.query.filter_by(
        group_id=group_id,
        user_id=current_user.id
    ).first()
    
    if not membership and not group.is_public:
        return jsonify({'error': 'Access denied'}), 403
    
    members = GroupMember.query.filter_by(group_id=group_id).all()
    member_data = []
    
    for member in members:
        user = User.query.get(member.user_id)
        member_data.append({
            'id': user.id,
            'username': user.username,
            'name': f"{user.first_name} {user.last_name}",
            'is_admin': member.is_admin,
            'joined_at': member.joined_at.isoformat()
        })
    
    return jsonify(member_data)

@groups_bp.route('/groups/<int:group_id>/delete', methods=['POST'])
@login_required
def delete_group(group_id):
    """Delete group (admin only)"""
    membership = GroupMember.query.filter_by(
        group_id=group_id,
        user_id=current_user.id,
        is_admin=True
    ).first()
    
    if not membership:
        flash('Only group admins can delete the group', 'error')
        return redirect(url_for('groups.group_detail', group_id=group_id))
    
    group = Group.query.get_or_404(group_id)
    
    try:
        db.session.delete(group)
        db.session.commit()
        flash(f'Group "{group.name}" deleted successfully', 'success')
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error deleting group: {str(e)}")
        flash('Error deleting group', 'error')
    
    return redirect(url_for('groups.groups'))