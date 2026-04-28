from datetime import datetime, date
from app import db
from enum import Enum


class ChildStatus(Enum):
    ENROLLED = 'enrolled'
    ACTIVE = 'active'
    SUSPENDED = 'suspended'
    WITHDRAWN = 'withdrawn'


class Gender(Enum):
    MALE = 'male'
    FEMALE = 'female'


class Child(db.Model):
    __tablename__ = 'children'
    
    id = db.Column(db.Integer, primary_key=True)
    child_no = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(80), nullable=False)
    gender = db.Column(db.Enum(Gender), nullable=False)
    birth_date = db.Column(db.Date, nullable=False)
    id_card = db.Column(db.String(18))
    class_id = db.Column(db.Integer, db.ForeignKey('classes.id'))
    parent_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    status = db.Column(db.Enum(ChildStatus), default=ChildStatus.ENROLLED)
    enrollment_date = db.Column(db.Date, nullable=False)
    withdrawal_date = db.Column(db.Date)
    address = db.Column(db.String(200))
    emergency_contact = db.Column(db.String(80))
    emergency_phone = db.Column(db.String(20))
    allergies = db.Column(db.Text)
    medical_history = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    class_info = db.relationship('Class', backref='children')
    parent = db.relationship('User', backref='children')
    
    def calculate_age(self):
        today = date.today()
        return today.year - self.birth_date.year - ((today.month, today.day) < (self.birth_date.month, self.birth_date.day))
    
    def to_dict(self):
        return {
            'id': self.id,
            'child_no': self.child_no,
            'name': self.name,
            'gender': self.gender.value,
            'birth_date': self.birth_date.isoformat() if self.birth_date else None,
            'age': self.calculate_age(),
            'id_card': self.id_card,
            'class_id': self.class_id,
            'class_name': self.class_info.class_name if self.class_info else None,
            'parent_id': self.parent_id,
            'parent_name': self.parent.name if self.parent else None,
            'status': self.status.value,
            'enrollment_date': self.enrollment_date.isoformat() if self.enrollment_date else None,
            'withdrawal_date': self.withdrawal_date.isoformat() if self.withdrawal_date else None,
            'address': self.address,
            'emergency_contact': self.emergency_contact,
            'emergency_phone': self.emergency_phone,
            'allergies': self.allergies,
            'medical_history': self.medical_history
        }


class MorningCheckStatus(Enum):
    NORMAL = 'normal'
    ABNORMAL = 'abnormal'
    SUSPICIOUS = 'suspicious'


class MorningCheck(db.Model):
    __tablename__ = 'morning_checks'
    
    id = db.Column(db.Integer, primary_key=True)
    child_id = db.Column(db.Integer, db.ForeignKey('children.id'), nullable=False)
    check_date = db.Column(db.Date, nullable=False)
    check_time = db.Column(db.Time, nullable=False)
    temperature = db.Column(db.Float)
    status = db.Column(db.Enum(MorningCheckStatus), default=MorningCheckStatus.NORMAL)
    symptoms = db.Column(db.String(200))
    notes = db.Column(db.Text)
    checker_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    child = db.relationship('Child', backref='morning_checks')
    checker = db.relationship('User', backref='conducted_checks')
    
    def to_dict(self):
        return {
            'id': self.id,
            'child_id': self.child_id,
            'child_name': self.child.name if self.child else None,
            'check_date': self.check_date.isoformat() if self.check_date else None,
            'check_time': str(self.check_time) if self.check_time else None,
            'temperature': self.temperature,
            'status': self.status.value,
            'symptoms': self.symptoms,
            'notes': self.notes,
            'checker_id': self.checker_id,
            'checker_name': self.checker.name if self.checker else None
        }


class AttendanceStatus(Enum):
    PRESENT = 'present'
    ABSENT = 'absent'
    LATE = 'late'
    EARLY_LEAVE = 'early_leave'


class Attendance(db.Model):
    __tablename__ = 'attendances'
    
    id = db.Column(db.Integer, primary_key=True)
    child_id = db.Column(db.Integer, db.ForeignKey('children.id'), nullable=False)
    attendance_date = db.Column(db.Date, nullable=False)
    check_in_time = db.Column(db.Time)
    check_out_time = db.Column(db.Time)
    status = db.Column(db.Enum(AttendanceStatus), default=AttendanceStatus.PRESENT)
    check_in_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    check_out_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    child = db.relationship('Child', backref='attendances')
    
    def to_dict(self):
        return {
            'id': self.id,
            'child_id': self.child_id,
            'child_name': self.child.name if self.child else None,
            'attendance_date': self.attendance_date.isoformat() if self.attendance_date else None,
            'check_in_time': str(self.check_in_time) if self.check_in_time else None,
            'check_out_time': str(self.check_out_time) if self.check_out_time else None,
            'status': self.status.value,
            'check_in_by': self.check_in_by,
            'check_out_by': self.check_out_by,
            'notes': self.notes
        }
