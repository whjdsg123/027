from datetime import datetime, date, timedelta
from decimal import Decimal
from app import db
from app.models.finance import FeeAccount, FeeStatus, Semester, FeeStandard, FeeType, Refund, RefundReason, FeeConsumption
from app.models.child import Child, Attendance, AttendanceStatus
from app.models.notification import Notification, NotificationType, NotificationPriority


class FinanceService:
    
    @staticmethod
    def check_child_can_attend(child_id):
        child = Child.query.get(child_id)
        if not child:
            return {
                'can_attend': False,
                'reason': '幼儿不存在',
                'overdue_amount': 0
            }
        
        active_semester = Semester.query.filter_by(is_active=True).first()
        if not active_semester:
            return {
                'can_attend': True,
                'reason': '无当前学期',
                'overdue_amount': 0
            }
        
        fee_account = FeeAccount.query.filter_by(
            child_id=child_id,
            semester_id=active_semester.id
        ).first()
        
        if not fee_account:
            return {
                'can_attend': False,
                'reason': '未创建费用账户，请先缴费',
                'overdue_amount': 0
            }
        
        if not fee_account.can_attend():
            return {
                'can_attend': False,
                'reason': f'欠费禁止入园，当前余额不足',
                'overdue_amount': float(abs(fee_account.balance)) if fee_account.balance < 0 else 0,
                'account_status': fee_account.status.value
            }
        
        return {
            'can_attend': True,
            'reason': '费用正常',
            'overdue_amount': 0,
            'balance': float(fee_account.balance) if fee_account.balance else 0
        }
    
    @staticmethod
    def create_fee_account(child_id, semester_id, class_level='小班'):
        child = Child.query.get(child_id)
        if not child:
            return None, '幼儿不存在'
        
        semester = Semester.query.get(semester_id)
        if not semester:
            return None, '学期不存在'
        
        existing = FeeAccount.query.filter_by(
            child_id=child_id,
            semester_id=semester_id
        ).first()
        if existing:
            return existing, '账户已存在'
        
        care_fee_standard = FeeStandard.query.filter_by(
            fee_type=FeeType.CARE_FEE,
            class_level=class_level,
            semester_id=semester_id
        ).first()
        
        meal_fee_standard = FeeStandard.query.filter_by(
            fee_type=FeeType.MEAL_FEE,
            class_level=class_level,
            semester_id=semester_id
        ).first()
        
        care_amount = care_fee_standard.amount if care_fee_standard else Decimal('0')
        meal_amount = meal_fee_standard.amount if meal_fee_standard else Decimal('0')
        frozen_amount = care_amount + meal_amount
        
        account = FeeAccount(
            child_id=child_id,
            semester_id=semester_id,
            care_fee_standard=care_amount,
            meal_fee_standard=meal_amount,
            frozen_amount=frozen_amount,
            paid_amount=Decimal('0'),
            consumed_amount=Decimal('0'),
            balance=Decimal('0'),
            status=FeeStatus.NORMAL
        )
        
        db.session.add(account)
        db.session.commit()
        
        return account, '创建成功'
    
    @staticmethod
    def calculate_refund_amount(account, unused_days):
        if not account or not account.semester:
            return Decimal('0')
        
        total_days = account.semester.get_total_days()
        if total_days <= 0:
            return Decimal('0')
        
        daily_care = account.care_fee_standard / Decimal(total_days) if account.care_fee_standard else Decimal('0')
        daily_meal = account.meal_fee_standard / Decimal(total_days) if account.meal_fee_standard else Decimal('0')
        total_daily = daily_care + daily_meal
        
        refund_amount = total_daily * Decimal(unused_days)
        
        if refund_amount > account.balance:
            refund_amount = account.balance
        
        return max(refund_amount, Decimal('0'))
    
    @staticmethod
    def create_refund(account_id, reason, unused_days, notes=None):
        account = FeeAccount.query.get(account_id)
        if not account:
            return None, '费用账户不存在'
        
        refund_amount = FinanceService.calculate_refund_amount(account, unused_days)
        
        if refund_amount <= 0:
            return None, '无可退金额'
        
        refund = Refund(
            child_id=account.child_id,
            account_id=account_id,
            semester_id=account.semester_id,
            amount=refund_amount,
            reason=RefundReason(reason),
            remaining_days=unused_days,
            daily_rate=refund_amount / Decimal(unused_days) if unused_days > 0 else Decimal('0'),
            status='pending',
            notes=notes
        )
        
        db.session.add(refund)
        db.session.commit()
        
        return refund, '退款申请创建成功'
    
    @staticmethod
    def approve_refund(refund_id, approver_id):
        refund = Refund.query.get(refund_id)
        if not refund:
            return False, '退款记录不存在'
        
        if refund.status != 'pending':
            return False, '退款已处理'
        
        account = FeeAccount.query.get(refund.account_id)
        if not account:
            return False, '费用账户不存在'
        
        if account.balance < refund.amount:
            return False, '账户余额不足'
        
        refund.status = 'approved'
        refund.approved_by = approver_id
        refund.approved_at = datetime.utcnow()
        
        account.balance -= refund.amount
        account.paid_amount -= refund.amount
        
        db.session.commit()
        
        return True, '退款审批通过'
    
    @staticmethod
    def daily_fee_consumption():
        today = date.today()
        active_semester = Semester.query.filter_by(is_active=True).first()
        
        if not active_semester:
            return 0
        
        attendances = Attendance.query.filter_by(
            attendance_date=today,
            status=AttendanceStatus.PRESENT
        ).all()
        
        consumed_count = 0
        
        for attendance in attendances:
            account = FeeAccount.query.filter_by(
                child_id=attendance.child_id,
                semester_id=active_semester.id
            ).first()
            
            if not account:
                continue
            
            total_days = active_semester.get_total_days()
            if total_days <= 0:
                continue
            
            daily_care = account.care_fee_standard / Decimal(total_days) if account.care_fee_standard else Decimal('0')
            daily_meal = account.meal_fee_standard / Decimal(total_days) if account.meal_fee_standard else Decimal('0')
            total_daily = daily_care + daily_meal
            
            consumption = FeeConsumption(
                account_id=account.id,
                child_id=attendance.child_id,
                consumption_date=today,
                care_fee_amount=daily_care,
                meal_fee_amount=daily_meal,
                total_amount=total_daily,
                attendance_id=attendance.id
            )
            
            account.consumed_amount += total_daily
            account.balance -= total_daily
            
            db.session.add(consumption)
            consumed_count += 1
        
        db.session.commit()
        
        return consumed_count
    
    @staticmethod
    def check_overdue_accounts():
        from app.config import Config
        
        active_semester = Semester.query.filter_by(is_active=True).first()
        if not active_semester:
            return []
        
        overdue_accounts = FeeAccount.query.filter(
            FeeAccount.semester_id == active_semester.id,
            FeeAccount.balance < 0,
            FeeAccount.status != FeeStatus.OVERDUE
        ).all()
        
        overdue_list = []
        
        for account in overdue_accounts:
            if account.last_payment_date:
                days_since_payment = (date.today() - account.last_payment_date).days
            else:
                days_since_payment = (date.today() - active_semester.start_date).days
            
            if days_since_payment >= Config.FEE_OVERDUE_DAYS:
                account.status = FeeStatus.OVERDUE
                account.overdue_days = days_since_payment
                
                overdue_list.append({
                    'account_id': account.id,
                    'child_id': account.child_id,
                    'child_name': account.child.name if account.child else None,
                    'overdue_amount': float(abs(account.balance)),
                    'overdue_days': days_since_payment
                })
        
        db.session.commit()
        
        return overdue_list
