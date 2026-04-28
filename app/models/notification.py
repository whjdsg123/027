from datetime import datetime, date
from app import db
from enum import Enum


class NotificationType(Enum):
    SYSTEM = 'system'
    PICKUP_REMINDER = 'pickup_reminder'
    VACCINE_REMINDER = 'vaccine_reminder'
    FEE_REMINDER = 'fee_reminder'
    ACHIEVEMENT_NOTICE = 'achievement_notice'
    ACTIVITY_NOTICE = 'activity_notice'
    APPROVAL_NOTICE = 'approval_notice'
    EMERGENCY = 'emergency'


class NotificationPriority(Enum):
    LOW = 'low'
    NORMAL = 'normal'
    HIGH = 'high'
    URGENT = 'urgent'


class TodoStatus(Enum):
    PENDING = 'pending'
    IN_PROGRESS = 'in_progress'
    COMPLETED = 'completed'
    CANCELLED = 'cancelled'
    OVERDUE = 'overdue'


class Notification(db.Model):
    __tablename__ = 'notifications'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    type = db.Column(db.Enum(NotificationType), nullable=False)
    priority = db.Column(db.Enum(NotificationPriority), default=NotificationPriority.NORMAL)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text)
    related_type = db.Column(db.String(50))
    related_id = db.Column(db.Integer)
    link_url = db.Column(db.String(500))
    is_read = db.Column(db.Boolean, default=False)
    read_time = db.Column(db.DateTime)
    is_sent = db.Column(db.Boolean, default=False)
    send_time = db.Column(db.DateTime)
    send_method = db.Column(db.String(50))
    email_sent = db.Column(db.Boolean, default=False)
    email_send_time = db.Column(db.DateTime)
    sms_sent = db.Column(db.Boolean, default=False)
    sms_send_time = db.Column(db.DateTime)
    push_sent = db.Column(db.Boolean, default=False)
    push_send_time = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    scheduled_send_time = db.Column(db.DateTime)
    
    user = db.relationship('User', backref='notifications')
    
    def mark_as_read(self):
        self.is_read = True
        self.read_time = datetime.utcnow()
        db.session.commit()
    
    def mark_as_sent(self, method='system'):
        self.is_sent = True
        self.send_time = datetime.utcnow()
        self.send_method = method
        db.session.commit()
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'user_name': self.user.name if self.user else None,
            'type': self.type.value,
            'priority': self.priority.value,
            'title': self.title,
            'content': self.content,
            'related_type': self.related_type,
            'related_id': self.related_id,
            'link_url': self.link_url,
            'is_read': self.is_read,
            'read_time': self.read_time.isoformat() if self.read_time else None,
            'is_sent': self.is_sent,
            'send_time': self.send_time.isoformat() if self.send_time else None,
            'email_sent': self.email_sent,
            'sms_sent': self.sms_sent,
            'push_sent': self.push_sent,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Todo(db.Model):
    __tablename__ = 'todos'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    priority = db.Column(db.Enum(NotificationPriority), default=NotificationPriority.NORMAL)
    status = db.Column(db.Enum(TodoStatus), default=TodoStatus.PENDING)
    due_date = db.Column(db.Date)
    due_time = db.Column(db.Time)
    assignee_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    creator_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    related_type = db.Column(db.String(50))
    related_id = db.Column(db.Integer)
    completed_at = db.Column(db.DateTime)
    completed_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    cancelled_at = db.Column(db.DateTime)
    cancelled_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    reminder_sent = db.Column(db.Boolean, default=False)
    reminder_sent_at = db.Column(db.DateTime)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    assignee = db.relationship('User', foreign_keys=[assignee_id], backref='assigned_todos')
    creator = db.relationship('User', foreign_keys=[creator_id], backref='created_todos')
    
    def is_overdue(self):
        if not self.due_date:
            return False
        return date.today() > self.due_date and self.status not in [TodoStatus.COMPLETED, TodoStatus.CANCELLED]
    
    def complete(self, user_id=None):
        self.status = TodoStatus.COMPLETED
        self.completed_at = datetime.utcnow()
        if user_id:
            self.completed_by = user_id
        db.session.commit()
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'priority': self.priority.value,
            'status': self.status.value,
            'due_date': self.due_date.isoformat() if self.due_date else None,
            'due_time': str(self.due_time) if self.due_time else None,
            'assignee_id': self.assignee_id,
            'assignee_name': self.assignee.name if self.assignee else None,
            'creator_id': self.creator_id,
            'creator_name': self.creator.name if self.creator else None,
            'related_type': self.related_type,
            'related_id': self.related_id,
            'is_overdue': self.is_overdue(),
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'completed_by': self.completed_by,
            'reminder_sent': self.reminder_sent,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class NotificationTemplate(db.Model):
    __tablename__ = 'notification_templates'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    type = db.Column(db.Enum(NotificationType), nullable=False)
    subject_template = db.Column(db.String(200))
    content_template = db.Column(db.Text)
    sms_template = db.Column(db.String(500))
    push_template = db.Column(db.String(200))
    variables = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'type': self.type.value,
            'subject_template': self.subject_template,
            'content_template': self.content_template,
            'sms_template': self.sms_template,
            'push_template': self.push_template,
            'variables': self.variables,
            'is_active': self.is_active,
            'description': self.description
        }


class NotificationLog(db.Model):
    __tablename__ = 'notification_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    notification_id = db.Column(db.Integer, db.ForeignKey('notifications.id'))
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    send_method = db.Column(db.String(50), nullable=False)
    status = db.Column(db.String(20), default='sent')
    error_message = db.Column(db.Text)
    recipient_info = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    notification = db.relationship('Notification', backref='send_logs')
    user = db.relationship('User', backref='notification_logs')
    
    def to_dict(self):
        return {
            'id': self.id,
            'notification_id': self.notification_id,
            'user_id': self.user_id,
            'user_name': self.user.name if self.user else None,
            'send_method': self.send_method,
            'status': self.status,
            'error_message': self.error_message,
            'recipient_info': self.recipient_info,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
