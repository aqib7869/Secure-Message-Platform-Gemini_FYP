# app/communities.py
from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for, current_app
from flask_login import login_required, current_user
from app import db
from app.models import Community, CommunityMember, CommunityPost, PostAttachment, User
import os
from datetime import datetime
from werkzeug.utils import secure_filename

communities_bp = Blueprint('communities', __name__)

@communities_bp.route('/communities')
@login_required
def communities():
    """List all communities"""
    user_communities = CommunityMember.query.filter_by(user_id=current_user.id).all()
    community_ids = [cm.community_id for cm in user_communities]
    
    user_communities_list = Community.query.filter(Community.id.in_(community_ids)).all() if community_ids else []
    public_communities = Community.query.filter_by(is_public=True).filter(Community.id.notin_(community_ids)).all() if community_ids else Community.query.filter_by(is_public=True).all()
    
    return render_template('communities.html',
                         user_communities=user_communities_list,
                         public_communities=public_communities)

@communities_bp.route('/communities/create', methods=['POST'])
@login_required
def create_community():
    """Create a new community"""
    name = request.form.get('name')
    description = request.form.get('description')
    is_public = request.form.get('is_public') == 'on'
    
    if not name:
        flash('Community name is required', 'error')
        return redirect(url_for('communities.communities'))
    
    # Check if community name exists
    existing = Community.query.filter_by(name=name).first()
    if existing:
        flash('Community name already exists', 'error')
        return redirect(url_for('communities.communities'))
    
    try:
        community = Community(
            name=name,
            description=description,
            owner_id=current_user.id,
            is_public=is_public
        )
        db.session.add(community)
        db.session.flush()  # Get community ID
        
        # Add owner as admin member
        member = CommunityMember(
            community_id=community.id,
            user_id=current_user.id,
            role='admin'
        )
        db.session.add(member)
        
        db.session.commit()
        flash(f'Community "{name}" created successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error creating community: {str(e)}")
        flash('Error creating community', 'error')
    
    return redirect(url_for('communities.communities'))

@communities_bp.route('/communities/<int:community_id>')
@login_required
def community_detail(community_id):
    """Community detail page with posts"""
    community = Community.query.get_or_404(community_id)
    
    # Check if user is member or community is public
    membership = CommunityMember.query.filter_by(
        community_id=community_id,
        user_id=current_user.id
    ).first()
    
    if not membership and not community.is_public:
        flash('You are not a member of this community', 'error')
        return redirect(url_for('communities.communities'))
    
    # Get community posts
    posts = CommunityPost.query.filter_by(community_id=community_id)\
        .order_by(CommunityPost.created_at.desc())\
        .all()
    
    # Get community members
    members = CommunityMember.query.filter_by(community_id=community_id).all()
    
    # Get member count
    member_count = CommunityMember.query.filter_by(community_id=community_id).count()
    
    return render_template('community_detail.html',
                         community=community,
                         posts=posts,
                         members=members,
                         member_count=member_count,
                         is_member=bool(membership),
                         is_admin=membership.role == 'admin' if membership else False,
                         is_owner=community.owner_id == current_user.id)

@communities_bp.route('/communities/<int:community_id>/join', methods=['POST'])
@login_required
def join_community(community_id):
    """Join a community"""
    community = Community.query.get_or_404(community_id)
    
    if not community.is_public:
        flash('This community is private', 'error')
        return redirect(url_for('communities.communities'))
    
    # Check if already member
    existing_member = CommunityMember.query.filter_by(
        community_id=community_id,
        user_id=current_user.id
    ).first()
    
    if existing_member:
        flash('You are already a member of this community', 'info')
        return redirect(url_for('communities.community_detail', community_id=community_id))
    
    try:
        member = CommunityMember(
            community_id=community_id,
            user_id=current_user.id,
            role='member'
        )
        db.session.add(member)
        db.session.commit()
        flash(f'You have joined "{community.name}"', 'success')
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error joining community: {str(e)}")
        flash('Error joining community', 'error')
    
    return redirect(url_for('communities.community_detail', community_id=community_id))

@communities_bp.route('/communities/<int:community_id>/leave', methods=['POST'])
@login_required
def leave_community(community_id):
    """Leave a community"""
    membership = CommunityMember.query.filter_by(
        community_id=community_id,
        user_id=current_user.id
    ).first_or_404()
    
    community = Community.query.get(community_id)
    
    # If owner is leaving, transfer ownership or delete community
    if community.owner_id == current_user.id:
        # Find another admin to transfer ownership
        new_owner = CommunityMember.query.filter_by(
            community_id=community_id,
            role='admin'
        ).filter(CommunityMember.user_id != current_user.id).first()
        
        if new_owner:
            community.owner_id = new_owner.user_id
            flash(f'Ownership transferred to {new_owner.user.username}', 'info')
        else:
            # No other admins, delete community
            db.session.delete(community)
            flash('Community deleted as owner left with no other admins', 'info')
            db.session.commit()
            return redirect(url_for('communities.communities'))
    
    try:
        db.session.delete(membership)
        db.session.commit()
        flash(f'You have left "{community.name}"', 'success')
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error leaving community: {str(e)}")
        flash('Error leaving community', 'error')
    
    return redirect(url_for('communities.communities'))

@communities_bp.route('/communities/<int:community_id>/post', methods=['POST'])
@login_required
def create_post(community_id):
    """Create a new post in community"""
    title = request.form.get('title')
    content = request.form.get('content')
    
    if not title or not content:
        flash('Title and content are required', 'error')
        return redirect(url_for('communities.community_detail', community_id=community_id))
    
    # Check if user is member
    membership = CommunityMember.query.filter_by(
        community_id=community_id,
        user_id=current_user.id
    ).first()
    
    if not membership:
        flash('You are not a member of this community', 'error')
        return redirect(url_for('communities.communities'))
    
    try:
        post = CommunityPost(
            community_id=community_id,
            author_id=current_user.id,
            title=title,
            content=content,
            created_at=datetime.utcnow()
        )
        db.session.add(post)
        db.session.flush()  # Get post ID
        
        # Handle file attachments
        if 'attachments' in request.files:
            files = request.files.getlist('attachments')
            for file in files:
                if file and file.filename:
                    # Secure filename
                    filename = secure_filename(file.filename)
                    file_path = os.path.join(
                        current_app.config['UPLOAD_FOLDER'],
                        'documents',
                        filename
                    )
                    
                    # Create directory if it doesn't exist
                    os.makedirs(os.path.dirname(file_path), exist_ok=True)
                    
                    # Save file
                    file.save(file_path)
                    
                    # Create attachment record
                    attachment = PostAttachment(
                        post_id=post.id,
                        filename=filename,
                        file_path=file_path,
                        file_size=os.path.getsize(file_path),
                        file_type=file.content_type
                    )
                    db.session.add(attachment)
        
        db.session.commit()
        flash('Post created successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error creating post: {str(e)}")
        flash('Error creating post', 'error')
    
    return redirect(url_for('communities.community_detail', community_id=community_id))

@communities_bp.route('/communities/list')
@login_required
def list_communities():
    """API endpoint to list communities"""
    try:
        user_communities = CommunityMember.query.filter_by(user_id=current_user.id).all()
        community_ids = [cm.community_id for cm in user_communities]
        
        user_communities_list = Community.query.filter(Community.id.in_(community_ids)).all() if community_ids else []
        public_communities = Community.query.filter_by(is_public=True).filter(Community.id.notin_(community_ids)).all() if community_ids else Community.query.filter_by(is_public=True).all()
        
        all_communities = []
        
        # Add user communities
        for community in user_communities_list:
            member_count = CommunityMember.query.filter_by(community_id=community.id).count()
            all_communities.append({
                'id': community.id,
                'name': community.name,
                'description': community.description,
                'member_count': member_count,
                'is_member': True,
                'is_public': community.is_public,
                'cover_image': community.cover_image
            })
        
        # Add public communities
        for community in public_communities:
            member_count = CommunityMember.query.filter_by(community_id=community.id).count()
            all_communities.append({
                'id': community.id,
                'name': community.name,
                'description': community.description,
                'member_count': member_count,
                'is_member': False,
                'is_public': community.is_public,
                'cover_image': community.cover_image
            })
        
        return jsonify(all_communities)
    except Exception as e:
        current_app.logger.error(f"Error listing communities: {str(e)}")
        return jsonify({'error': 'Failed to load communities'}), 500

@communities_bp.route('/communities/search')
@login_required
def search_communities():
    """Search communities"""
    try:
        query = request.args.get('q', '').strip()
        if len(query) < 2:
            return jsonify([])
        
        communities = Community.query.filter(
            Community.name.contains(query) | Community.description.contains(query)
        ).filter_by(is_public=True).all()
        
        results = []
        for community in communities:
            member_count = CommunityMember.query.filter_by(community_id=community.id).count()
            is_member = CommunityMember.query.filter_by(
                community_id=community.id,
                user_id=current_user.id
            ).first() is not None
            
            results.append({
                'id': community.id,
                'name': community.name,
                'description': community.description,
                'member_count': member_count,
                'is_member': is_member,
                'is_public': community.is_public,
                'cover_image': community.cover_image
            })
        
        return jsonify(results)
    except Exception as e:
        current_app.logger.error(f"Error searching communities: {str(e)}")
        return jsonify([])

@communities_bp.route('/communities/join', methods=['POST'])
@login_required
def join_community_api():
    """API endpoint to join community"""
    try:
        data = request.get_json()
        community_id = data.get('community_id')
        
        if not community_id:
            return jsonify({'success': False, 'error': 'Community ID required'}), 400
        
        community = Community.query.get_or_404(community_id)
        
        if not community.is_public:
            return jsonify({'success': False, 'error': 'This community is private'}), 403
        
        # Check if already member
        existing_member = CommunityMember.query.filter_by(
            community_id=community_id,
            user_id=current_user.id
        ).first()
        
        if existing_member:
            return jsonify({'success': False, 'error': 'You are already a member'}), 400
        
        member = CommunityMember(
            community_id=community_id,
            user_id=current_user.id,
            role='member'
        )
        db.session.add(member)
        db.session.commit()
        
        return jsonify({'success': True, 'message': f'Successfully joined {community.name}'})
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error joining community: {str(e)}")
        return jsonify({'success': False, 'error': 'Failed to join community'}), 500

@communities_bp.route('/communities/leave', methods=['POST'])
@login_required
def leave_community_api():
    """API endpoint to leave community"""
    try:
        data = request.get_json()
        community_id = data.get('community_id')
        
        if not community_id:
            return jsonify({'success': False, 'error': 'Community ID required'}), 400
        
        membership = CommunityMember.query.filter_by(
            community_id=community_id,
            user_id=current_user.id
        ).first()
        
        if not membership:
            return jsonify({'success': False, 'error': 'You are not a member'}), 400
        
        community = Community.query.get(community_id)
        db.session.delete(membership)
        db.session.commit()
        
        return jsonify({'success': True, 'message': f'Successfully left {community.name}'})
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error leaving community: {str(e)}")
        return jsonify({'success': False, 'error': 'Failed to leave community'}), 500

@communities_bp.route('/communities/<int:community_id>/members')
@login_required
def community_members(community_id):
    """Get community members"""
    community = Community.query.get_or_404(community_id)
    
    # Check if user is member
    membership = CommunityMember.query.filter_by(
        community_id=community_id,
        user_id=current_user.id
    ).first()
    
    if not membership and not community.is_public:
        return jsonify({'error': 'Access denied'}), 403
    
    members = CommunityMember.query.filter_by(community_id=community_id).all()
    member_data = []
    
    for member in members:
        user = User.query.get(member.user_id)
        member_data.append({
            'id': user.id,
            'username': user.username,
            'name': f"{user.first_name} {user.last_name}",
            'role': member.role,
            'joined_at': member.joined_at.isoformat(),
            'is_owner': community.owner_id == user.id
        })
    
    return jsonify(member_data)

@communities_bp.route('/communities/<int:community_id>/post/<int:post_id>/delete', methods=['POST'])
@login_required
def delete_post(community_id, post_id):
    """Delete a post"""
    post = CommunityPost.query.get_or_404(post_id)
    
    # Check if user is author or community admin
    membership = CommunityMember.query.filter_by(
        community_id=community_id,
        user_id=current_user.id
    ).first()
    
    if not membership or (post.author_id != current_user.id and membership.role not in ['admin', 'moderator']):
        flash('You do not have permission to delete this post', 'error')
        return redirect(url_for('communities.community_detail', community_id=community_id))
    
    try:
        # Delete attachments
        for attachment in post.attachments:
            if os.path.exists(attachment.file_path):
                os.remove(attachment.file_path)
        
        db.session.delete(post)
        db.session.commit()
        flash('Post deleted successfully', 'success')
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error deleting post: {str(e)}")
        flash('Error deleting post', 'error')
    
    return redirect(url_for('communities.community_detail', community_id=community_id))