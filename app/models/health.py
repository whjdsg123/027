from datetime import datetime, date
from app import db
from enum import Enum


class MedicalType(Enum):
    ROUTINE = 'routine'
    SPECIALIST = 'specialist'
    EMERGENCY = 'emergency'
    DENTAL = 'dental'
    EYE = 'eye'
    OTHER = 'other'


class HealthRecord(db.Model):
    __tablename__ = 'health_records'
    
    id = db.Column(db.Integer, primary_key=True)
    child_id = db.Column(db.Integer, db.ForeignKey('children.id'), nullable=False)
    record_date = db.Column(db.Date, nullable=False)
    medical_type = db.Column(db.Enum(MedicalType), default=MedicalType.ROUTINE)
    description = db.Column(db.Text)
    diagnosis = db.Column(db.Text)
    treatment = db.Column(db.Text)
    doctor_name = db.Column(db.String(80))
    hospital = db.Column(db.String(100))
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    child = db.relationship('Child', backref='health_records')
    
    def to_dict(self):
        return {
            'id': self.id,
            'child_id': self.child_id,
            'child_name': self.child.name if self.child else None,
            'record_date': self.record_date.isoformat() if self.record_date else None,
            'medical_type': self.medical_type.value,
            'description': self.description,
            'diagnosis': self.diagnosis,
            'treatment': self.treatment,
            'doctor_name': self.doctor_name,
            'hospital': self.hospital,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Vaccination(db.Model):
    __tablename__ = 'vaccinations'
    
    id = db.Column(db.Integer, primary_key=True)
    child_id = db.Column(db.Integer, db.ForeignKey('children.id'), nullable=False)
    vaccine_name = db.Column(db.String(100), nullable=False)
    vaccine_type = db.Column(db.String(50))
    manufacturer = db.Column(db.String(100))
    lot_number = db.Column(db.String(50))
    scheduled_date = db.Column(db.Date)
    administered_date = db.Column(db.Date)
    administered = db.Column(db.Boolean, default=False)
    administered_by = db.Column(db.String(80))
    administered_location = db.Column(db.String(100))
    dose_number = db.Column(db.Integer, default=1)
    total_doses = db.Column(db.Integer, default=1)
    next_due_date = db.Column(db.Date)
    reaction = db.Column(db.Text)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    child = db.relationship('Child', backref='vaccinations')
    
    def is_due_soon(self, days=7):
        if not self.next_due_date or self.administered:
            return False
        today = date.today()
        days_until_due = (self.next_due_date - today).days
        return 0 <= days_until_due <= days
    
    def is_overdue(self):
        if not self.next_due_date or self.administered:
            return False
        return date.today() > self.next_due_date
    
    def to_dict(self):
        return {
            'id': self.id,
            'child_id': self.child_id,
            'child_name': self.child.name if self.child else None,
            'vaccine_name': self.vaccine_name,
            'vaccine_type': self.vaccine_type,
            'manufacturer': self.manufacturer,
            'lot_number': self.lot_number,
            'scheduled_date': self.scheduled_date.isoformat() if self.scheduled_date else None,
            'administered_date': self.administered_date.isoformat() if self.administered_date else None,
            'administered': self.administered,
            'administered_by': self.administered_by,
            'administered_location': self.administered_location,
            'dose_number': self.dose_number,
            'total_doses': self.total_doses,
            'next_due_date': self.next_due_date.isoformat() if self.next_due_date else None,
            'reaction': self.reaction,
            'notes': self.notes,
            'is_due_soon': self.is_due_soon(),
            'is_overdue': self.is_overdue(),
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class GrowthRecord(db.Model):
    __tablename__ = 'growth_records'
    
    id = db.Column(db.Integer, primary_key=True)
    child_id = db.Column(db.Integer, db.ForeignKey('children.id'), nullable=False)
    record_date = db.Column(db.Date, nullable=False)
    height = db.Column(db.Float)
    weight = db.Column(db.Float)
    head_circumference = db.Column(db.Float)
    bmi = db.Column(db.Float)
    height_percentile = db.Column(db.Integer)
    weight_percentile = db.Column(db.Integer)
    bmi_percentile = db.Column(db.Integer)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    child = db.relationship('Child', backref='growth_records')
    
    def calculate_bmi(self):
        if self.height and self.weight and self.height > 0:
            height_m = self.height / 100.0
            return round(self.weight / (height_m * height_m), 2)
        return None
    
    def to_dict(self):
        return {
            'id': self.id,
            'child_id': self.child_id,
            'child_name': self.child.name if self.child else None,
            'record_date': self.record_date.isoformat() if self.record_date else None,
            'height': self.height,
            'weight': self.weight,
            'head_circumference': self.head_circumference,
            'bmi': self.bmi or self.calculate_bmi(),
            'height_percentile': self.height_percentile,
            'weight_percentile': self.weight_percentile,
            'bmi_percentile': self.bmi_percentile,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class MedicalVisit(db.Model):
    __tablename__ = 'medical_visits'
    
    id = db.Column(db.Integer, primary_key=True)
    child_id = db.Column(db.Integer, db.ForeignKey('children.id'), nullable=False)
    visit_date = db.Column(db.Date, nullable=False)
    hospital = db.Column(db.String(100))
    department = db.Column(db.String(50))
    doctor_name = db.Column(db.String(80))
    chief_complaint = db.Column(db.Text)
    diagnosis = db.Column(db.Text)
    prescription = db.Column(db.Text)
    is_return_visit = db.Column(db.Boolean, default=False)
    return_visit_date = db.Column(db.Date)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    child = db.relationship('Child', backref='medical_visits')
    
    def to_dict(self):
        return {
            'id': self.id,
            'child_id': self.child_id,
            'child_name': self.child.name if self.child else None,
            'visit_date': self.visit_date.isoformat() if self.visit_date else None,
            'hospital': self.hospital,
            'department': self.department,
            'doctor_name': self.doctor_name,
            'chief_complaint': self.chief_complaint,
            'diagnosis': self.diagnosis,
            'prescription': self.prescription,
            'is_return_visit': self.is_return_visit,
            'return_visit_date': self.return_visit_date.isoformat() if self.return_visit_date else None,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Allergy(db.Model):
    __tablename__ = 'allergies'
    
    id = db.Column(db.Integer, primary_key=True)
    child_id = db.Column(db.Integer, db.ForeignKey('children.id'), nullable=False)
    allergen = db.Column(db.String(100), nullable=False)
    allergen_type = db.Column(db.String(50))
    reaction = db.Column(db.Text)
    severity = db.Column(db.String(20))
    is_active = db.Column(db.Boolean, default=True)
    diagnosed_date = db.Column(db.Date)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    child = db.relationship('Child', backref='allergies')
    
    def to_dict(self):
        return {
            'id': self.id,
            'child_id': self.child_id,
            'child_name': self.child.name if self.child else None,
            'allergen': self.allergen,
            'allergen_type': self.allergen_type,
            'reaction': self.reaction,
            'severity': self.severity,
            'is_active': self.is_active,
            'diagnosed_date': self.diagnosed_date.isoformat() if self.diagnosed_date else None,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Medication(db.Model):
    __tablename__ = 'medications'
    
    id = db.Column(db.Integer, primary_key=True)
    child_id = db.Column(db.Integer, db.ForeignKey('children.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    generic_name = db.Column(db.String(100))
    dosage = db.Column(db.String(50))
    frequency = db.Column(db.String(50))
    route = db.Column(db.String(50))
    start_date = db.Column(db.Date)
    end_date = db.Column(db.Date)
    is_current = db.Column(db.Boolean, default=True)
    prescribed_by = db.Column(db.String(80))
    indication = db.Column(db.Text)
    side_effects = db.Column(db.Text)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    child = db.relationship('Child', backref='medications')
    
    def to_dict(self):
        return {
            'id': self.id,
            'child_id': self.child_id,
            'child_name': self.child.name if self.child else None,
            'name': self.name,
            'generic_name': self.generic_name,
            'dosage': self.dosage,
            'frequency': self.frequency,
            'route': self.route,
            'start_date': self.start_date.isoformat() if self.start_date else None,
            'end_date': self.end_date.isoformat() if self.end_date else None,
            'is_current': self.is_current,
            'prescribed_by': self.prescribed_by,
            'indication': self.indication,
            'side_effects': self.side_effects,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class HealthSummary(db.Model):
    __tablename__ = 'health_summaries'
    
    id = db.Column(db.Integer, primary_key=True)
    child_id = db.Column(db.Integer, db.ForeignKey('children.id'), nullable=False, unique=True)
    blood_type = db.Column(db.String(10))
    rh_factor = db.Column(db.String(10))
    allergies_count = db.Column(db.Integer, default=0)
    active_allergies_count = db.Column(db.Integer, default=0)
    medications_count = db.Column(db.Integer, default=0)
    current_medications_count = db.Column(db.Integer, default=0)
    vaccinations_count = db.Column(db.Integer, default=0)
    pending_vaccinations_count = db.Column(db.Integer, default=0)
    overdue_vaccinations_count = db.Column(db.Integer, default=0)
    last_checkup_date = db.Column(db.Date)
    next_checkup_date = db.Column(db.Date)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    child = db.relationship('Child', backref='health_summary', uselist=False)
    
    def to_dict(self):
        return {
            'id': self.id,
            'child_id': self.child_id,
            'child_name': self.child.name if self.child else None,
            'blood_type': self.blood_type,
            'rh_factor': self.rh_factor,
            'allergies_count': self.allergies_count,
            'active_allergies_count': self.active_allergies_count,
            'medications_count': self.medications_count,
            'current_medications_count': self.current_medications_count,
            'vaccinations_count': self.vaccinations_count,
            'pending_vaccinations_count': self.pending_vaccinations_count,
            'overdue_vaccinations_count': self.overdue_vaccinations_count,
            'last_checkup_date': self.last_checkup_date.isoformat() if self.last_checkup_date else None,
            'next_checkup_date': self.next_checkup_date.isoformat() if self.next_checkup_date else None,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
