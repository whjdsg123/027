from datetime import datetime, date, time
from app import db
from enum import Enum


class CourseStatus(Enum):
    DRAFT = 'draft'
    PUBLISHED = 'published'
    ARCHIVED = 'archived'
    CANCELLED = 'cancelled'


class EnrollmentStatus(Enum):
    ENROLLED = 'enrolled'
    COMPLETED = 'completed'
    DROPPED = 'dropped'
    TRANSFERRED = 'transferred'


class DayOfWeek(Enum):
    MONDAY = 'monday'
    TUESDAY = 'tuesday'
    WEDNESDAY = 'wednesday'
    THURSDAY = 'thursday'
    FRIDAY = 'friday'
    SATURDAY = 'saturday'
    SUNDAY = 'sunday'


class Course(db.Model):
    __tablename__ = 'courses'
    
    id = db.Column(db.Integer, primary_key=True)
    course_no = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    course_type = db.Column(db.String(50))
    class_level = db.Column(db.String(20))
    teacher_id = db.Column(db.Integer, db.ForeignKey('teachers.id'))
    max_students = db.Column(db.Integer, default=30)
    current_students = db.Column(db.Integer, default=0)
    start_date = db.Column(db.Date)
    end_date = db.Column(db.Date)
    status = db.Column(db.Enum(CourseStatus), default=CourseStatus.DRAFT)
    location = db.Column(db.String(100))
    materials = db.Column(db.Text)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    teacher = db.relationship('Teacher', backref='courses')
    
    def get_total_weeks(self):
        if self.start_date and self.end_date:
            return (self.end_date - self.start_date).days // 7 + 1
        return 0
    
    def get_remaining_weeks(self):
        if self.end_date:
            today = date.today()
            if today > self.end_date:
                return 0
            return (self.end_date - today).days // 7 + 1
        return 0
    
    def to_dict(self):
        return {
            'id': self.id,
            'course_no': self.course_no,
            'name': self.name,
            'description': self.description,
            'course_type': self.course_type,
            'class_level': self.class_level,
            'teacher_id': self.teacher_id,
            'teacher_name': self.teacher.user.name if self.teacher and self.teacher.user else None,
            'max_students': self.max_students,
            'current_students': self.current_students,
            'start_date': self.start_date.isoformat() if self.start_date else None,
            'end_date': self.end_date.isoformat() if self.end_date else None,
            'status': self.status.value,
            'location': self.location,
            'materials': self.materials,
            'notes': self.notes,
            'total_weeks': self.get_total_weeks(),
            'remaining_weeks': self.get_remaining_weeks(),
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class CourseSchedule(db.Model):
    __tablename__ = 'course_schedules'
    
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    day_of_week = db.Column(db.Enum(DayOfWeek), nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    location = db.Column(db.String(100))
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    course = db.relationship('Course', backref='schedules')
    
    def get_duration_minutes(self):
        if self.start_time and self.end_time:
            start = datetime.combine(date.today(), self.start_time)
            end = datetime.combine(date.today(), self.end_time)
            return int((end - start).total_seconds() / 60)
        return 0
    
    def to_dict(self):
        return {
            'id': self.id,
            'course_id': self.course_id,
            'course_name': self.course.name if self.course else None,
            'day_of_week': self.day_of_week.value,
            'start_time': str(self.start_time) if self.start_time else None,
            'end_time': str(self.end_time) if self.end_time else None,
            'duration_minutes': self.get_duration_minutes(),
            'location': self.location,
            'notes': self.notes
        }


class Enrollment(db.Model):
    __tablename__ = 'enrollments'
    
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    child_id = db.Column(db.Integer, db.ForeignKey('children.id'), nullable=False)
    enrollment_date = db.Column(db.Date, nullable=False, default=date.today)
    status = db.Column(db.Enum(EnrollmentStatus), default=EnrollmentStatus.ENROLLED)
    progress = db.Column(db.Integer, default=0)
    grade = db.Column(db.String(20))
    attendance_count = db.Column(db.Integer, default=0)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    course = db.relationship('Course', backref='enrollments')
    child = db.relationship('Child', backref='enrollments')
    
    def to_dict(self):
        return {
            'id': self.id,
            'course_id': self.course_id,
            'course_name': self.course.name if self.course else None,
            'child_id': self.child_id,
            'child_name': self.child.name if self.child else None,
            'enrollment_date': self.enrollment_date.isoformat() if self.enrollment_date else None,
            'status': self.status.value,
            'progress': self.progress,
            'grade': self.grade,
            'attendance_count': self.attendance_count,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class CourseAttendance(db.Model):
    __tablename__ = 'course_attendances'
    
    id = db.Column(db.Integer, primary_key=True)
    enrollment_id = db.Column(db.Integer, db.ForeignKey('enrollments.id'), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    child_id = db.Column(db.Integer, db.ForeignKey('children.id'), nullable=False)
    attendance_date = db.Column(db.Date, nullable=False)
    is_present = db.Column(db.Boolean, default=True)
    check_in_time = db.Column(db.Time)
    check_out_time = db.Column(db.Time)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    enrollment = db.relationship('Enrollment', backref='course_attendances')
    course = db.relationship('Course', backref='attendance_records')
    child = db.relationship('Child', backref='course_attendances')
    
    def to_dict(self):
        return {
            'id': self.id,
            'enrollment_id': self.enrollment_id,
            'course_id': self.course_id,
            'course_name': self.course.name if self.course else None,
            'child_id': self.child_id,
            'child_name': self.child.name if self.child else None,
            'attendance_date': self.attendance_date.isoformat() if self.attendance_date else None,
            'is_present': self.is_present,
            'check_in_time': str(self.check_in_time) if self.check_in_time else None,
            'check_out_time': str(self.check_out_time) if self.check_out_time else None,
            'notes': self.notes
        }


class CourseMaterial(db.Model):
    __tablename__ = 'course_materials'
    
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    file_name = db.Column(db.String(200))
    file_path = db.Column(db.String(500))
    file_type = db.Column(db.String(50))
    file_size = db.Column(db.Integer)
    week_number = db.Column(db.Integer)
    sort_order = db.Column(db.Integer, default=0)
    is_visible = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    course = db.relationship('Course', backref='materials')
    
    def to_dict(self):
        return {
            'id': self.id,
            'course_id': self.course_id,
            'course_name': self.course.name if self.course else None,
            'title': self.title,
            'description': self.description,
            'file_name': self.file_name,
            'file_path': self.file_path,
            'file_type': self.file_type,
            'file_size': self.file_size,
            'week_number': self.week_number,
            'sort_order': self.sort_order,
            'is_visible': self.is_visible,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
