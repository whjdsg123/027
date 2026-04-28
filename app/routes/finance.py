from datetime import datetime, date
from flask import Blueprint, request, jsonify
from app import db
from app.models.finance import (
    Semester, SemesterStatus, FeeStandard, FeeType, FeeAccount, FeeStatus,
    Payment, PaymentMethod, Refund, RefundReason, FeeConsumption
)
from app.models.child import Child
from app.models.user import User, Class
from app.services.finance_service import FinanceService

finance_bp = Blueprint('finance', __name__)


@finance_bp.route('/semesters', methods=['GET'])
def get_semesters():
    is_active = request.args.get('is_active', type=bool)
    status = request.args.get('status')
    
    query = Semester.query
    
    if is_active is not None:
        query = query.filter_by(is_active=is_active)
    if status:
        query = query.filter_by(status=SemesterStatus(status))
    
    semesters = query.order_by(Semester.start_date.desc()).all()
    
    return jsonify({
        'success': True,
        'data': [s.to_dict() for s in semesters]
    })


@finance_bp.route('/semesters', methods=['POST'])
def create_semester():
    data = request.get_json()
    
    semester_no = data.get('semester_no') or f"SEM{datetime.now().strftime('%Y%m%d%H%M%S')}"
    
    semester = Semester(
        name=data['name'],
        semester_no=semester_no,
        start_date=datetime.strptime(data['start_date'], '%Y-%m-%d').date(),
        end_date=datetime.strptime(data['end_date'], '%Y-%m-%d').date(),
        status=SemesterStatus.UPCOMING,
        is_active=False
    )
    
    db.session.add(semester)
    db.session.commit()
    
    return jsonify({'success': True, 'data': semester.to_dict(), 'message': '学期创建成功'}), 201


@finance_bp.route('/semesters/<int:semester_id>', methods=['PUT'])
def update_semester(semester_id):
    semester = Semester.query.get_or_404(semester_id)
    data = request.get_json()
    
    for key in ['name']:
        if key in data:
            setattr(semester, key, data[key])
    
    for date_key in ['start_date', 'end_date']:
        if date_key in data and data[date_key]:
            setattr(semester, date_key, datetime.strptime(data[date_key], '%Y-%m-%d').date())
    
    if 'status' in data:
        semester.status = SemesterStatus(data['status'])
    if 'is_active' in data:
        if data['is_active']:
            Semester.query.update({'is_active': False})
            db.session.flush()
        semester.is_active = data['is_active']
    
    db.session.commit()
    return jsonify({'success': True, 'data': semester.to_dict(), 'message': '学期更新成功'})


@finance_bp.route('/fee-standards', methods=['GET'])
def get_fee_standards():
    fee_type = request.args.get('type')
    class_level = request.args.get('class_level')
    semester_id = request.args.get('semester_id', type=int)
    
    query = FeeStandard.query
    
    if fee_type:
        query = query.filter_by(fee_type=FeeType(fee_type))
    if class_level:
        query = query.filter_by(class_level=class_level)
    if semester_id:
        query = query.filter_by(semester_id=semester_id)
    
    standards = query.all()
    
    return jsonify({
        'success': True,
        'data': [s.to_dict() for s in standards]
    })


@finance_bp.route('/fee-standards', methods=['POST'])
def create_fee_standard():
    data = request.get_json()
    
    standard = FeeStandard(
        fee_type=FeeType(data['type']),
        name=data['name'],
        amount=data['amount'],
        class_level=data.get('class_level'),
        semester_id=data.get('semester_id'),
        description=data.get('description')
    )
    
    db.session.add(standard)
    db.session.commit()
    
    return jsonify({'success': True, 'data': standard.to_dict(), 'message': '费用标准创建成功'}), 201


@finance_bp.route('/fee-accounts', methods=['GET'])
def get_fee_accounts():
    child_id = request.args.get('child_id', type=int)
    semester_id = request.args.get('semester_id', type=int)
    status = request.args.get('status')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    query = FeeAccount.query
    
    if child_id:
        query = query.filter_by(child_id=child_id)
    if semester_id:
        query = query.filter_by(semester_id=semester_id)
    if status:
        query = query.filter_by(status=FeeStatus(status))
    
    pagination = query.order_by(FeeAccount.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'success': True,
        'data': [a.to_dict() for a in pagination.items],
        'total': pagination.total,
        'page': page,
        'per_page': per_page
    })


@finance_bp.route('/fee-accounts/<int:account_id>', methods=['GET'])
def get_fee_account(account_id):
    account = FeeAccount.query.get_or_404(account_id)
    return jsonify({'success': True, 'data': account.to_dict()})


@finance_bp.route('/fee-accounts', methods=['POST'])
def create_fee_account():
    data = request.get_json()
    
    child = Child.query.get(data.get('child_id'))
    if not child:
        return jsonify({'success': False, 'message': '幼儿不存在'}), 404
    
    class_level = '小班'
    if child.class_info:
        class_level = child.class_info.level
    
    account, message = FinanceService.create_fee_account(
        child_id=data['child_id'],
        semester_id=data.get('semester_id'),
        class_level=data.get('class_level', class_level)
    )
    
    if not account:
        return jsonify({'success': False, 'message': message}), 400
    
    return jsonify({'success': True, 'data': account.to_dict(), 'message': message}), 201


@finance_bp.route('/payments', methods=['GET'])
def get_payments():
    child_id = request.args.get('child_id', type=int)
    account_id = request.args.get('account_id', type=int)
    is_verified = request.args.get('is_verified', type=bool)
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    query = Payment.query
    
    if child_id:
        query = query.filter_by(child_id=child_id)
    if account_id:
        query = query.filter_by(account_id=account_id)
    if is_verified is not None:
        query = query.filter_by(is_verified=is_verified)
    
    pagination = query.order_by(Payment.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'success': True,
        'data': [p.to_dict() for p in pagination.items],
        'total': pagination.total,
        'page': page,
        'per_page': per_page
    })


@finance_bp.route('/payments', methods=['POST'])
def create_payment():
    data = request.get_json()
    
    child = Child.query.get(data.get('child_id'))
    if not child:
        return jsonify({'success': False, 'message': '幼儿不存在'}), 404
    
    payment_no = data.get('payment_no') or f"PAY{datetime.now().strftime('%Y%m%d%H%M%S')}"
    
    payment = Payment(
        payment_no=payment_no,
        child_id=data['child_id'],
        account_id=data.get('account_id'),
        semester_id=data.get('semester_id'),
        amount=data['amount'],
        method=PaymentMethod(data['method']),
        fee_type=FeeType(data['fee_type']) if data.get('fee_type') else None,
        transaction_id=data.get('transaction_id'),
        payer_name=data.get('payer_name'),
        notes=data.get('notes'),
        is_verified=False
    )
    
    db.session.add(payment)
    db.session.commit()
    
    return jsonify({'success': True, 'data': payment.to_dict(), 'message': '缴费记录创建成功，等待确认'}), 201


@finance_bp.route('/payments/<int:payment_id>/verify', methods=['POST'])
def verify_payment(payment_id):
    payment = Payment.query.get_or_404(payment_id)
    data = request.get_json()
    
    if payment.is_verified:
        return jsonify({'success': False, 'message': '已确认'}), 400
    
    payment.is_verified = True
    payment.verified_by = data.get('verified_by')
    payment.verified_at = datetime.utcnow()
    payment.last_payment_date = date.today()
    
    if payment.account_id:
        account = FeeAccount.query.get(payment.account_id)
        if account:
            account.paid_amount += payment.amount
            account.balance += payment.amount
            account.last_payment_date = date.today()
    
    db.session.commit()
    
    return jsonify({'success': True, 'data': payment.to_dict(), 'message': '缴费已确认'})


@finance_bp.route('/refunds', methods=['GET'])
def get_refunds():
    child_id = request.args.get('child_id', type=int)
    account_id = request.args.get('account_id', type=int)
    status = request.args.get('status')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    query = Refund.query
    
    if child_id:
        query = query.filter_by(child_id=child_id)
    if account_id:
        query = query.filter_by(account_id=account_id)
    if status:
        query = query.filter_by(status=status)
    
    pagination = query.order_by(Refund.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'success': True,
        'data': [r.to_dict() for r in pagination.items],
        'total': pagination.total,
        'page': page,
        'per_page': per_page
    })


@finance_bp.route('/refunds', methods=['POST'])
def create_refund():
    data = request.get_json()
    
    refund, message = FinanceService.create_refund(
        account_id=data['account_id'],
        reason=data['reason'],
        unused_days=data['unused_days'],
        notes=data.get('notes')
    )
    
    if not refund:
        return jsonify({'success': False, 'message': message}), 400
    
    return jsonify({'success': True, 'data': refund.to_dict(), 'message': message}), 201


@finance_bp.route('/refunds/<int:refund_id>/approve', methods=['POST'])
def approve_refund(refund_id):
    data = request.get_json()
    
    success, message = FinanceService.approve_refund(
        refund_id=refund_id,
        approver_id=data.get('approver_id')
    )
    
    if not success:
        return jsonify({'success': False, 'message': message}), 400
    
    refund = Refund.query.get(refund_id)
    return jsonify({'success': True, 'data': refund.to_dict(), 'message': message})


@finance_bp.route('/check-overdue', methods=['GET'])
def check_overdue_accounts():
    overdue_list = FinanceService.check_overdue_accounts()
    
    return jsonify({
        'success': True,
        'data': {
            'count': len(overdue_list),
            'overdue_accounts': overdue_list
        }
    })


@finance_bp.route('/daily-consumption', methods=['POST'])
def run_daily_consumption():
    count = FinanceService.daily_fee_consumption()
    
    return jsonify({
        'success': True,
        'message': f'已处理 {count} 条费用消耗记录',
        'count': count
    })


@finance_bp.route('/fee-consumptions', methods=['GET'])
def get_fee_consumptions():
    child_id = request.args.get('child_id', type=int)
    account_id = request.args.get('account_id', type=int)
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    query = FeeConsumption.query
    
    if child_id:
        query = query.filter_by(child_id=child_id)
    if account_id:
        query = query.filter_by(account_id=account_id)
    if start_date:
        query = query.filter(FeeConsumption.consumption_date >= datetime.strptime(start_date, '%Y-%m-%d').date())
    if end_date:
        query = query.filter(FeeConsumption.consumption_date <= datetime.strptime(end_date, '%Y-%m-%d').date())
    
    pagination = query.order_by(FeeConsumption.consumption_date.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'success': True,
        'data': [c.to_dict() for c in pagination.items],
        'total': pagination.total,
        'page': page,
        'per_page': per_page
    })


@finance_bp.route('/statistics', methods=['GET'])
def get_finance_statistics():
    active_semester = Semester.query.filter_by(is_active=True).first()
    
    if not active_semester:
        return jsonify({'success': True, 'data': {'message': '无当前学期'}})
    
    accounts = FeeAccount.query.filter_by(semester_id=active_semester.id).all()
    
    total_paid = sum(float(a.paid_amount) for a in accounts)
    total_consumed = sum(float(a.consumed_amount) for a in accounts)
    total_balance = sum(float(a.balance) for a in accounts)
    
    overdue_count = sum(1 for a in accounts if a.status == FeeStatus.OVERDUE)
    negative_balance_count = sum(1 for a in accounts if float(a.balance) < 0)
    
    return jsonify({
        'success': True,
        'data': {
            'semester': active_semester.name,
            'total_accounts': len(accounts),
            'total_paid': total_paid,
            'total_consumed': total_consumed,
            'total_balance': total_balance,
            'overdue_count': overdue_count,
            'negative_balance_count': negative_balance_count
        }
    })
