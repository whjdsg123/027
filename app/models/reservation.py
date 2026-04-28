from datetime import datetime
from app import db
from enum import Enum


class ResourceType(Enum):
    ACTIVITY_ROOM = 'activity_room'
    NAP_BED = 'nap_bed'


class ReservationStatus(Enum):
    PENDING = 'pending'
    CONFIRMED = 'confirmed'
    CHECKED_IN = 'checked_in'
    COMPLETED = 'completed'
    CANCELLED = 'cancelled'


class Resource(db.Model):
    __tablename__ = 'resources'
    
    id = db.Column(db.Integer, primary_key=True)
    resource_no = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    type = db.Column(db.Enum(ResourceType), nullable=False)
    location = db.Column(db.String(100))
    capacity = db.Column(db.Integer, default=1)
    class_level_required = db.Column(db.String(20))
    is_available = db.Column(db.Boolean, default=True)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'resource_no': self.resource_no,
            'name': self.name,
            'type': self.type.value,
            'location': self.location,
            'capacity': self.capacity,
            'class_level_required': self.class_level_required,
            'is_available': self.is_available,
            'description': self.description,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Reservation(db.Model):
    __tablename__ = 'reservations'
    
    id = db.Column(db.Integer, primary_key=True)
    reservation_no = db.Column(db.String(30), unique=True, nullable=False)
    resource_id = db.Column(db.Integer, db.ForeignKey('resources.id'), nullable=False)
    class_id = db.Column(db.Integer, db.ForeignKey('classes.id'))
    requester_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    purpose = db.Column(db.String(200))
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.Enum(ReservationStatus), default=ReservationStatus.PENDING)
    check_in_time = db.Column(db.DateTime)
    check_out_time = db.Column(db.DateTime)
    actual_duration_minutes = db.Column(db.Integer)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    resource = db.relationship('Resource', backref='reservations')
    class_info = db.relationship('Class', backref='reservations')
    requester = db.relationship('User', backref='reservations')
    
    def calculate_duration(self):
        if self.check_in_time and self.check_out_time:
            delta = self.check_out_time - self.check_in_time
            return int(delta.total_seconds() / 60)
        return None
    
    def to_dict(self):
        return {
            'id': self.id,
            'reservation_no': self.reservation_no,
            'resource_id': self.resource_id,
            'resource_name': self.resource.name if self.resource else None,
            'class_id': self.class_id,
            'class_name': self.class_info.class_name if self.class_info else None,
            'requester_id': self.requester_id,
            'requester_name': self.requester.name if self.requester else None,
            'purpose': self.purpose,
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'status': self.status.value,
            'check_in_time': self.check_in_time.isoformat() if self.check_in_time else None,
            'check_out_time': self.check_out_time.isoformat() if self.check_out_time else None,
            'actual_duration_minutes': self.actual_duration_minutes,
            'notes': self.notes
        }
