from datetime import datetime, date
from app import db
from enum import Enum


class FeeType(Enum):
    CARE_FEE = 'care_fee'
    MEAL_FEE = 'meal_fee'
    OTHER = 'other'


class SemesterStatus(Enum):
    UPCOMING = 'upcoming'
    ACTIVE = 'active'
    COMPLETED = 'completed'


class PaymentMethod(Enum):
    CASH = 'cash'
    WECHAT = 'wechat'
    ALIPAY = 'alipay'
    BANK_TRANSFER = 'bank_transfer'


class RefundReason(Enum):
    WITHDRAWAL = 'withdrawal'
    TRANSFER = 'transfer'
    ABSENCE = 'absence'
    OTHER = 'other'


class FeeStatus(Enum):
    NORMAL = 'normal'
    OVERDUE = 'overdue'
    SUSPENDED = 'suspended'


class Semester(db.Model):
    __tablename__ = 'semesters'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    semester_no = db.Column(db.String(20), unique=True)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.Enum(SemesterStatus), default=SemesterStatus.UPCOMING)
    is_active = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def get_total_days(self):
        if self.start_date and self.end_date:
            return (self.end_date - self.start_date).days + 1
        return 0
    
    def get_remaining_days(self):
        today = date.today()
        if self.end_date and today <= self.end_date:
            return (self.end_date - today).days + 1
        return 0
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'semester_no': self.semester_no,
            'start_date': self.start_date.isoformat() if self.start_date else None,
            'end_date': self.end_date.isoformat() if self.end_date else None,
            'status': self.status.value,
            'is_active': self.is_active,
            'total_days': self.get_total_days(),
            'remaining_days': self.get_remaining_days()
        }


class FeeStandard(db.Model):
    __tablename__ = 'fee_standards'
    
    id = db.Column(db.Integer, primary_key=True)
    fee_type = db.Column(db.Enum(FeeType), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    class_level = db.Column(db.String(20))
    semester_id = db.Column(db.Integer, db.ForeignKey('semesters.id'))
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    semester = db.relationship('Semester', backref='fee_standards')
    
    def to_dict(self):
        return {
            'id': self.id,
            'fee_type': self.fee_type.value,
            'name': self.name,
            'amount': float(self.amount) if self.amount else 0,
            'class_level': self.class_level,
            'semester_id': self.semester_id,
            'semester_name': self.semester.name if self.semester else None,
            'description': self.description
        }


class FeeAccount(db.Model):
    __tablename__ = 'fee_accounts'
    
    id = db.Column(db.Integer, primary_key=True)
    child_id = db.Column(db.Integer, db.ForeignKey('children.id'), nullable=False)
    semester_id = db.Column(db.Integer, db.ForeignKey('semesters.id'), nullable=False)
    care_fee_standard = db.Column(db.Numeric(10, 2), default=0)
    meal_fee_standard = db.Column(db.Numeric(10, 2), default=0)
    frozen_amount = db.Column(db.Numeric(10, 2), default=0)
    paid_amount = db.Column(db.Numeric(10, 2), default=0)
    consumed_amount = db.Column(db.Numeric(10, 2), default=0)
    balance = db.Column(db.Numeric(10, 2), default=0)
    status = db.Column(db.Enum(FeeStatus), default=FeeStatus.NORMAL)
    last_payment_date = db.Column(db.Date)
    overdue_days = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    child = db.relationship('Child', backref='fee_accounts')
    semester = db.relationship('Semester', backref='fee_accounts')
    
    def is_overdue(self):
        return self.status == FeeStatus.OVERDUE and self.balance < 0
    
    def can_attend(self):
        if self.is_overdue():
            return False
        if self.balance < 0:
            return False
        return True
    
    def get_remaining_amount(self):
        return float(self.balance) if self.balance else 0
    
    def to_dict(self):
        return {
            'id': self.id,
            'child_id': self.child_id,
            'child_name': self.child.name if self.child else None,
            'semester_id': self.semester_id,
            'semester_name': self.semester.name if self.semester else None,
            'care_fee_standard': float(self.care_fee_standard) if self.care_fee_standard else 0,
            'meal_fee_standard': float(self.meal_fee_standard) if self.meal_fee_standard else 0,
            'frozen_amount': float(self.frozen_amount) if self.frozen_amount else 0,
            'paid_amount': float(self.paid_amount) if self.paid_amount else 0,
            'consumed_amount': float(self.consumed_amount) if self.consumed_amount else 0,
            'balance': float(self.balance) if self.balance else 0,
            'status': self.status.value,
            'is_overdue': self.is_overdue(),
            'can_attend': self.can_attend(),
            'last_payment_date': self.last_payment_date.isoformat() if self.last_payment_date else None,
            'overdue_days': self.overdue_days
        }


class Payment(db.Model):
    __tablename__ = 'payments'
    
    id = db.Column(db.Integer, primary_key=True)
    payment_no = db.Column(db.String(30), unique=True, nullable=False)
    child_id = db.Column(db.Integer, db.ForeignKey('children.id'), nullable=False)
    account_id = db.Column(db.Integer, db.ForeignKey('fee_accounts.id'))
    semester_id = db.Column(db.Integer, db.ForeignKey('semesters.id'))
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    method = db.Column(db.Enum(PaymentMethod), nullable=False)
    fee_type = db.Column(db.Enum(FeeType))
    transaction_id = db.Column(db.String(100))
    payer_name = db.Column(db.String(80))
    notes = db.Column(db.Text)
    is_verified = db.Column(db.Boolean, default=False)
    verified_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    verified_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    child = db.relationship('Child', backref='payments')
    account = db.relationship('FeeAccount', backref='payments')
    semester = db.relationship('Semester', backref='payments')
    
    def to_dict(self):
        return {
            'id': self.id,
            'payment_no': self.payment_no,
            'child_id': self.child_id,
            'child_name': self.child.name if self.child else None,
            'account_id': self.account_id,
            'semester_id': self.semester_id,
            'amount': float(self.amount) if self.amount else 0,
            'method': self.method.value,
            'fee_type': self.fee_type.value if self.fee_type else None,
            'transaction_id': self.transaction_id,
            'payer_name': self.payer_name,
            'notes': self.notes,
            'is_verified': self.is_verified,
            'verified_at': self.verified_at.isoformat() if self.verified_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Refund(db.Model):
    __tablename__ = 'refunds'
    
    id = db.Column(db.Integer, primary_key=True)
    refund_no = db.Column(db.String(30), unique=True, nullable=False)
    child_id = db.Column(db.Integer, db.ForeignKey('children.id'), nullable=False)
    account_id = db.Column(db.Integer, db.ForeignKey('fee_accounts.id'))
    semester_id = db.Column(db.Integer, db.ForeignKey('semesters.id'))
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    reason = db.Column(db.Enum(RefundReason), nullable=False)
    reason_detail = db.Column(db.Text)
    remaining_days = db.Column(db.Integer)
    daily_rate = db.Column(db.Numeric(10, 2))
    method = db.Column(db.Enum(PaymentMethod))
    transaction_id = db.Column(db.String(100))
    status = db.Column(db.String(20), default='pending')
    approved_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    approved_at = db.Column(db.DateTime)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    child = db.relationship('Child', backref='refunds')
    account = db.relationship('FeeAccount', backref='refunds')
    semester = db.relationship('Semester', backref='refunds')
    
    def calculate_refund_amount(self, account, unused_days):
        if not account or not account.semester:
            return 0
        total_days = account.semester.get_total_days()
        if total_days <= 0:
            return 0
        daily_care = account.care_fee_standard / total_days if account.care_fee_standard else 0
        daily_meal = account.meal_fee_standard / total_days if account.meal_fee_standard else 0
        total_daily = daily_care + daily_meal
        return total_daily * unused_days
    
    def to_dict(self):
        return {
            'id': self.id,
            'refund_no': self.refund_no,
            'child_id': self.child_id,
            'child_name': self.child.name if self.child else None,
            'account_id': self.account_id,
            'semester_id': self.semester_id,
            'amount': float(self.amount) if self.amount else 0,
            'reason': self.reason.value,
            'reason_detail': self.reason_detail,
            'remaining_days': self.remaining_days,
            'daily_rate': float(self.daily_rate) if self.daily_rate else 0,
            'method': self.method.value if self.method else None,
            'transaction_id': self.transaction_id,
            'status': self.status,
            'approved_at': self.approved_at.isoformat() if self.approved_at else None,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class FeeConsumption(db.Model):
    __tablename__ = 'fee_consumptions'
    
    id = db.Column(db.Integer, primary_key=True)
    account_id = db.Column(db.Integer, db.ForeignKey('fee_accounts.id'), nullable=False)
    child_id = db.Column(db.Integer, db.ForeignKey('children.id'), nullable=False)
    consumption_date = db.Column(db.Date, nullable=False)
    care_fee_amount = db.Column(db.Numeric(10, 2), default=0)
    meal_fee_amount = db.Column(db.Numeric(10, 2), default=0)
    total_amount = db.Column(db.Numeric(10, 2), default=0)
    attendance_id = db.Column(db.Integer, db.ForeignKey('attendances.id'))
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    account = db.relationship('FeeAccount', backref='consumptions')
    child = db.relationship('Child', backref='fee_consumptions')
    attendance = db.relationship('Attendance', backref='fee_consumption')
    
    def to_dict(self):
        return {
            'id': self.id,
            'account_id': self.account_id,
            'child_id': self.child_id,
            'consumption_date': self.consumption_date.isoformat() if self.consumption_date else None,
            'care_fee_amount': float(self.care_fee_amount) if self.care_fee_amount else 0,
            'meal_fee_amount': float(self.meal_fee_amount) if self.meal_fee_amount else 0,
            'total_amount': float(self.total_amount) if self.total_amount else 0,
            'notes': self.notes
        }
