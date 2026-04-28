from datetime import datetime
from app import db
from werkzeug.security import generate_password_hash, check_password_hash
from enum import Enum


class UserRole(Enum):
    ADMIN = 'admin'
    TEACHER = 'teacher'
    PARENT = 'parent'


class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.Enum(UserRole), nullable=False)
    name = db.Column(db.String(80), nullable=False)
    phone = db.Column(db.String(20))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'role': self.role.value,
            'name': self.name,
            'phone': self.phone,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Teacher(db.Model):
    __tablename__ = 'teachers'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    teacher_no = db.Column(db.String(20), unique=True, nullable=False)
    position = db.Column(db.String(50))
    qualification = db.Column(db.String(100))
    hire_date = db.Column(db.Date)
    
    user = db.relationship('User', backref='teacher_profile')
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'teacher_no': self.teacher_no,
            'position': self.position,
            'qualification': self.qualification,
            'hire_date': self.hire_date.isoformat() if self.hire_date else None,
            'name': self.user.name if self.user else None
        }


class Class(db.Model):
    __tablename__ = 'classes'
    
    id = db.Column(db.Integer, primary_key=True)
    class_name = db.Column(db.String(50), nullable=False)
    class_no = db.Column(db.String(20), unique=True, nullable=False)
    level = db.Column(db.String(20), nullable=False)
    capacity = db.Column(db.Integer, default=30)
    current_count = db.Column(db.Integer, default=0)
    head_teacher_id = db.Column(db.Integer, db.ForeignKey('teachers.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    head_teacher = db.relationship('Teacher', backref='managed_classes')
    
    def to_dict(self):
        return {
            'id': self.id,
            'class_name': self.class_name,
            'class_no': self.class_no,
            'level': self.level,
            'capacity': self.capacity,
            'current_count': self.current_count,
            'head_teacher_id': self.head_teacher_id,
            'head_teacher_name': self.head_teacher.user.name if self.head_teacher else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
