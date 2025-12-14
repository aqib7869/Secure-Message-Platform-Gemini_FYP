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

class CommunityType(Enum):
    GROUP = "group"
    COMMUNITY = "community"

class InviteType(Enum):
    SINGLE_USE = "single_use"
    MULTI_USE = "multi_use"
    UNLIMITED = "unlimited"

class Community(db.Model):
    __tablename__ = 'communities'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    type = db.Column(db.Enum(CommunityType), nullable=False, default=CommunityType.GROUP)
    privacy = db.Column(db.Enum(PrivacyType), nullable=False, default=PrivacyType.PUBLIC)
    owner_id = db.Column(db.String(36), nullable=False)
    avatar_url = db.Column(db.String(255))
    cover_url = db.Column(db.String(255))
    member_count = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Settings
    allow_anonymous = db.Column(db.Boolean, default=True)
    auto_approve_members = db.Column(db.Boolean, default=True)
    members_can_invite = db.Column(db.Boolean, default=True)
    
    # Relationships
    memberships = db.relationship('Membership', backref='community', lazy='dynamic', cascade='all, delete-orphan')
    messages = db.relationship('Message', backref='community', lazy='dynamic', cascade='all, delete-orphan')
    invites = db.relationship('Invite', backref='community', lazy='dynamic', cascade='all, delete-orphan')
    
    __table_args__ = (
        Index('idx_community_privacy', 'privacy'),
        Index('idx_community_type', 'type'),
        Index('idx_community_owner', 'owner_id'),
    )

class Membership(db.Model):
    __tablename__ = 'memberships'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    community_id = db.Column(db.String(36), db.ForeignKey('communities.id'), nullable=False)
    user_id = db.Column(db.String(36), nullable=True)  # Nullable for anonymous users
    anonymous_handle = db.Column(db.String(50))  # For anonymous users
    role = db.Column(db.Enum(RoleType), nullable=False, default=RoleType.MEMBER)
    is_anonymous = db.Column(db.Boolean, default=False)
    is_banned = db.Column(db.Boolean, default=False)
    is_muted = db.Column(db.Boolean, default=False)
    mute_until = db.Column(db.DateTime)
    joined_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_seen = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_membership_community_user', 'community_id', 'user_id'),
        Index('idx_membership_role', 'role'),
        db.UniqueConstraint('community_id', 'user_id', name='unique_community_user'),
    )

class Message(db.Model):
    __tablename__ = 'messages'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    community_id = db.Column(db.String(36), db.ForeignKey('communities.id'), nullable=False)
    sender_id = db.Column(db.String(36))  # Nullable for anonymous users
    sender_handle = db.Column(db.String(50))  # For anonymous users
    content = db.Column(db.Text)
    message_type = db.Column(db.String(20), default='text')  # text, image, file, announcement
    file_url = db.Column(db.String(255))
    file_name = db.Column(db.String(255))
    file_size = db.Column(db.Integer)
    is_pinned = db.Column(db.Boolean, default=False)
    is_deleted = db.Column(db.Boolean, default=False)
    is_edited = db.Column(db.Boolean, default=False)
    reply_to_id = db.Column(db.String(36), db.ForeignKey('messages.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    reactions = db.relationship('MessageReaction', backref='message', lazy='dynamic', cascade='all, delete-orphan')
    replies = db.relationship('Message', backref=db.backref('parent', remote_side=[id]), lazy='dynamic')
    
    __table_args__ = (
        Index('idx_message_community_created', 'community_id', 'created_at'),
        Index('idx_message_pinned', 'is_pinned'),
        Index('idx_message_sender', 'sender_id'),
    )

class MessageReaction(db.Model):
    __tablename__ = 'message_reactions'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    message_id = db.Column(db.String(36), db.ForeignKey('messages.id'), nullable=False)
    user_id = db.Column(db.String(36))  # Nullable for anonymous users
    user_handle = db.Column(db.String(50))  # For anonymous users
    emoji = db.Column(db.String(10), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_reaction_message', 'message_id'),
        db.UniqueConstraint('message_id', 'user_id', 'emoji', name='unique_user_message_emoji'),
    )

class Invite(db.Model):
    __tablename__ = 'invites'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    community_id = db.Column(db.String(36), db.ForeignKey('communities.id'), nullable=False)
    created_by = db.Column(db.String(36), nullable=False)
    invite_code = db.Column(db.String(32), unique=True, nullable=False)
    invite_type = db.Column(db.Enum(InviteType), nullable=False, default=InviteType.MULTI_USE)
    usage_limit = db.Column(db.Integer)  # Null for unlimited
    usage_count = db.Column(db.Integer, default=0)
    expires_at = db.Column(db.DateTime)
    assigned_role = db.Column(db.Enum(RoleType), default=RoleType.MEMBER)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.invite_code:
            self.invite_code = secrets.token_urlsafe(16)
    
    @property
    def is_expired(self):
        return self.expires_at and datetime.utcnow() > self.expires_at
    
    @property
    def is_usage_exceeded(self):
        return self.usage_limit and self.usage_count >= self.usage_limit
    
    @property
    def is_valid(self):
        return self.is_active and not self.is_expired and not self.is_usage_exceeded
    
    __table_args__ = (
        Index('idx_invite_code', 'invite_code'),
        Index('idx_invite_community', 'community_id'),
    )

class AuditLog(db.Model):
    __tablename__ = 'audit_logs'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    community_id = db.Column(db.String(36), db.ForeignKey('communities.id'), nullable=False)
    actor_id = db.Column(db.String(36))  # Who performed the action
    actor_handle = db.Column(db.String(50))  # For anonymous users
    target_id = db.Column(db.String(36))  # Target of the action (user, message, etc.)
    action = db.Column(db.String(50), nullable=False)  # ban_member, delete_message, etc.
    details = db.Column(db.JSON)  # Additional action details
    ip_address = db.Column(db.String(45))
    user_agent = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_audit_community_created', 'community_id', 'created_at'),
        Index('idx_audit_actor', 'actor_id'),
        Index('idx_audit_action', 'action'),
    )

class Notification(db.Model):
    __tablename__ = 'notifications'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = db.Column(db.String(36), nullable=False)
    community_id = db.Column(db.String(36), db.ForeignKey('communities.id'))
    message_id = db.Column(db.String(36), db.ForeignKey('messages.id'))
    type = db.Column(db.String(30), nullable=False)  # pinned_message, announcement, etc.
    title = db.Column(db.String(100), nullable=False)
    content = db.Column(db.Text)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_notification_user_created', 'user_id', 'created_at'),
        Index('idx_notification_unread', 'user_id', 'is_read'),
    )

class AnonymousUser(db.Model):
    __tablename__ = 'anonymous_users'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = db.Column(db.String(64), unique=True, nullable=False)
    handle = db.Column(db.String(50), nullable=False)
    ip_address = db.Column(db.String(45))
    user_agent = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_seen = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_anonymous_session', 'session_id'),
        Index('idx_anonymous_handle', 'handle'),
    )