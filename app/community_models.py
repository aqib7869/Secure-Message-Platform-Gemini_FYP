from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta
import uuid
import secrets
from enum import Enum
from sqlalchemy import Index

db = SQLAlchemy()

class RoleType(Enum):
    OWNER = "owner"
    ADMIN = "admin"
    MODERATOR = "moderator"
    MEMBER = "member"
    GUEST = "guest"

class PrivacyType(Enum):
    PUBLIC = "public"
    PRIVATE = "private"
    HIDDEN = "hidden"

class InviteType(Enum):
    SINGLE_USE = "single_use"
    MULTI_USE = "multi_use"
    UNLIMITED = "unlimited"

class Community(db.Model):
    __tablename__ = 'communities'
    
    id = db.Column(db.Integer, primary_key=True)
    uuid = db.Column(db.String(36), unique=True, nullable=False, default=lambda: str(uuid.uuid4()))
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    privacy = db.Column(db.Enum(PrivacyType), default=PrivacyType.PUBLIC)
    avatar_url = db.Column(db.String(255))
    cover_url = db.Column(db.String(255))
    member_count = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    memberships = db.relationship('CommunityMembership', backref='community', lazy='dynamic', cascade='all, delete-orphan')
    messages = db.relationship('CommunityMessage', backref='community', lazy='dynamic', cascade='all, delete-orphan')
    invites = db.relationship('CommunityInvite', backref='community', lazy='dynamic', cascade='all, delete-orphan')
    
    __table_args__ = (
        Index('idx_community_privacy', 'privacy'),
        Index('idx_community_created', 'created_at'),
    )

class CommunityMembership(db.Model):
    __tablename__ = 'community_memberships'
    
    id = db.Column(db.Integer, primary_key=True)
    community_id = db.Column(db.Integer, db.ForeignKey('communities.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)  # Nullable for anonymous users
    anonymous_handle = db.Column(db.String(50))  # For anonymous users
    role = db.Column(db.Enum(RoleType), default=RoleType.MEMBER)
    is_anonymous = db.Column(db.Boolean, default=False)
    is_banned = db.Column(db.Boolean, default=False)
    is_muted = db.Column(db.Boolean, default=False)
    mute_until = db.Column(db.DateTime)
    joined_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_membership_community_user', 'community_id', 'user_id'),
        Index('idx_membership_role', 'role'),
    )

class CommunityMessage(db.Model):
    __tablename__ = 'community_messages'
    
    id = db.Column(db.Integer, primary_key=True)
    uuid = db.Column(db.String(36), unique=True, nullable=False, default=lambda: str(uuid.uuid4()))
    community_id = db.Column(db.Integer, db.ForeignKey('communities.id'), nullable=False)
    sender_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    anonymous_handle = db.Column(db.String(50))
    content = db.Column(db.Text)
    message_type = db.Column(db.String(20), default='text')  # text, image, file, announcement
    attachment_url = db.Column(db.String(255))
    is_pinned = db.Column(db.Boolean, default=False)
    is_deleted = db.Column(db.Boolean, default=False)
    deleted_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    reply_to = db.Column(db.Integer, db.ForeignKey('community_messages.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    reactions = db.relationship('MessageReaction', backref='message', lazy='dynamic', cascade='all, delete-orphan')
    replies = db.relationship('CommunityMessage', backref=db.backref('parent', remote_side=[id]), lazy='dynamic')
    
    __table_args__ = (
        Index('idx_message_community_created', 'community_id', 'created_at'),
        Index('idx_message_pinned', 'is_pinned'),
    )

class MessageReaction(db.Model):
    __tablename__ = 'message_reactions'
    
    id = db.Column(db.Integer, primary_key=True)
    message_id = db.Column(db.Integer, db.ForeignKey('community_messages.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    anonymous_handle = db.Column(db.String(50))
    emoji = db.Column(db.String(10), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_reaction_message_user', 'message_id', 'user_id'),
    )

class CommunityInvite(db.Model):
    __tablename__ = 'community_invites'
    
    id = db.Column(db.Integer, primary_key=True)
    uuid = db.Column(db.String(36), unique=True, nullable=False, default=lambda: str(uuid.uuid4()))
    community_id = db.Column(db.Integer, db.ForeignKey('communities.id'), nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    invite_code = db.Column(db.String(32), unique=True, nullable=False, default=lambda: secrets.token_urlsafe(16))
    invite_type = db.Column(db.Enum(InviteType), default=InviteType.MULTI_USE)
    usage_limit = db.Column(db.Integer)
    usage_count = db.Column(db.Integer, default=0)
    assigned_role = db.Column(db.Enum(RoleType), default=RoleType.MEMBER)
    expires_at = db.Column(db.DateTime)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_invite_code', 'invite_code'),
        Index('idx_invite_community', 'community_id'),
    )

class AuditLog(db.Model):
    __tablename__ = 'audit_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    community_id = db.Column(db.Integer, db.ForeignKey('communities.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    action = db.Column(db.String(50), nullable=False)  # join, leave, ban, unban, delete_message, pin_message, etc.
    target_user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    target_message_id = db.Column(db.Integer, db.ForeignKey('community_messages.id'))
    details = db.Column(db.JSON)
    ip_address = db.Column(db.String(45))
    user_agent = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_audit_community_created', 'community_id', 'created_at'),
        Index('idx_audit_action', 'action'),
    )

class UserSettings(db.Model):
    __tablename__ = 'user_settings'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, unique=True)
    theme = db.Column(db.String(10), default='light')  # light, dark
    notifications_enabled = db.Column(db.Boolean, default=True)
    email_notifications = db.Column(db.Boolean, default=True)
    anonymous_mode_default = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

# Add indexes for better performance
def create_indexes():
    """Create additional indexes for better query performance"""
    pass