from datetime import datetime, date, time
from flask import Blueprint, request, jsonify
from app import db
from app.models.child import Child, MorningCheck, Attendance, ChildStatus, Gender, MorningCheckStatus, AttendanceStatus
from app.models.user import User, Class
from app.services.finance_service import FinanceService

child_bp = Blueprint('child', __name__)


@child_bp.route('/children', methods=['GET'])
def get_children():
    class_id = request.args.get('class_id', type=int)
    status = request.args.get('status')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    query = Child.query
    
    if class_id:
        query = query.filter_by(class_id=class_id)
    if status:
        query = query.filter_by(status=ChildStatus(status))
    
    pagination = query.order_by(Child.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'success': True,
        'data': [child.to_dict() for child in pagination.items],
        'total': pagination.total,
        'page': page,
        'per_page': per_page
    })


@child_bp.route('/children/<int:child_id>', methods=['GET'])
def get_child(child_id):
    child = Child.query.get_or_404(child_id)
    return jsonify({'success': True, 'data': child.to_dict()})


@child_bp.route('/children', methods=['POST'])
def create_child():
    data = request.get_json()
    
    if not data.get('name'):
        return jsonify({'success': False, 'message': '请提供幼儿姓名'}), 400
    
    class_info = None
    if data.get('class_id'):
        class_info = Class.query.get(data.get('class_id'))
        if not class_info:
            return jsonify({'success': False, 'message': '班级不存在'}), 404
    
    child_no = data.get('child_no') or f"CH{datetime.now().strftime('%Y%m%d%H%M%S')}"
    
    child = Child(
        child_no=child_no,
        name=data['name'],
        gender=Gender(data['gender']) if data.get('gender') else Gender.MALE,
        birth_date=datetime.strptime(data['birth_date'], '%Y-%m-%d').date() if data.get('birth_date') else None,
        id_card=data.get('id_card'),
        class_id=data.get('class_id'),
        parent_id=data.get('parent_id'),
        status=ChildStatus.ENROLLED,
        enrollment_date=datetime.strptime(data['enrollment_date'], '%Y-%m-%d').date() if data.get('enrollment_date') else date.today(),
        address=data.get('address'),
        emergency_contact=data.get('emergency_contact'),
        emergency_phone=data.get('emergency_phone'),
        allergies=data.get('allergies'),
        medical_history=data.get('medical_history')
    )
    
    db.session.add(child)
    db.session.commit()
    
    return jsonify({'success': True, 'data': child.to_dict(), 'message': '幼儿信息创建成功'}), 201


@child_bp.route('/children/<int:child_id>', methods=['PUT'])
def update_child(child_id):
    child = Child.query.get_or_404(child_id)
    data = request.get_json()
    
    for key in ['name', 'id_card', 'address', 'emergency_contact', 'emergency_phone', 'allergies', 'medical_history']:
        if key in data:
            setattr(child, key, data[key])
    
    if 'gender' in data:
        child.gender = Gender(data['gender'])
    if 'birth_date' in data and data['birth_date']:
        child.birth_date = datetime.strptime(data['birth_date'], '%Y-%m-%d').date()
    if 'class_id' in data:
        class_info = Class.query.get(data['class_id'])
        if class_info:
            child.class_id = data['class_id']
    if 'status' in data:
        child.status = ChildStatus(data['status'])
    
    db.session.commit()
    return jsonify({'success': True, 'data': child.to_dict(), 'message': '幼儿信息更新成功'})


@child_bp.route('/children/<int:child_id>', methods=['DELETE'])
def delete_child(child_id):
    child = Child.query.get_or_404(child_id)
    child.status = ChildStatus.WITHDRAWN
    child.withdrawal_date = date.today()
    db.session.commit()
    return jsonify({'success': True, 'message': '幼儿已退学'})


@child_bp.route('/children/<int:child_id>/check-attendance', methods=['GET'])
def check_child_attendance_eligibility(child_id):
    result = FinanceService.check_child_can_attend(child_id)
    return jsonify(result)


@child_bp.route('/morning-checks', methods=['GET'])
def get_morning_checks():
    child_id = request.args.get('child_id', type=int)
    check_date = request.args.get('check_date')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    query = MorningCheck.query
    
    if child_id:
        query = query.filter_by(child_id=child_id)
    if check_date:
        query = query.filter_by(check_date=datetime.strptime(check_date, '%Y-%m-%d').date())
    
    pagination = query.order_by(MorningCheck.check_date.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'success': True,
        'data': [mc.to_dict() for mc in pagination.items],
        'total': pagination.total,
        'page': page,
        'per_page': per_page
    })


@child_bp.route('/morning-checks', methods=['POST'])
def create_morning_check():
    data = request.get_json()
    
    child = Child.query.get(data.get('child_id'))
    if not child:
        return jsonify({'success': False, 'message': '幼儿不存在'}), 404
    
    fee_check = FinanceService.check_child_can_attend(data.get('child_id'))
    if not fee_check['can_attend']:
        return jsonify({
            'success': False,
            'message': fee_check['reason'],
            'overdue_amount': fee_check.get('overdue_amount', 0)
        }), 403
    
    check_date = datetime.strptime(data['check_date'], '%Y-%m-%d').date() if data.get('check_date') else date.today()
    
    existing = MorningCheck.query.filter_by(
        child_id=data.get('child_id'),
        check_date=check_date
    ).first()
    
    if existing:
        return jsonify({'success': False, 'message': '今日已完成晨检'}), 400
    
    morning_check = MorningCheck(
        child_id=data['child_id'],
        check_date=check_date,
        check_time=datetime.strptime(data['check_time'], '%H:%M:%S').time() if data.get('check_time') else datetime.now().time(),
        temperature=data.get('temperature'),
        status=MorningCheckStatus(data['status']) if data.get('status') else MorningCheckStatus.NORMAL,
        symptoms=data.get('symptoms'),
        notes=data.get('notes'),
        checker_id=data.get('checker_id')
    )
    
    db.session.add(morning_check)
    
    if morning_check.status == MorningCheckStatus.NORMAL:
        attendance = Attendance(
            child_id=data['child_id'],
            attendance_date=check_date,
            check_in_time=datetime.now().time(),
            status=AttendanceStatus.PRESENT,
            check_in_by=data.get('checker_id')
        )
        db.session.add(attendance)
    
    db.session.commit()
    
    return jsonify({
        'success': True,
        'data': {
            'morning_check': morning_check.to_dict(),
            'fee_check': fee_check
        },
        'message': '晨检完成'
    }), 201


@child_bp.route('/attendances', methods=['GET'])
def get_attendances():
    child_id = request.args.get('child_id', type=int)
    attendance_date = request.args.get('attendance_date')
    status = request.args.get('status')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    query = Attendance.query
    
    if child_id:
        query = query.filter_by(child_id=child_id)
    if attendance_date:
        query = query.filter_by(attendance_date=datetime.strptime(attendance_date, '%Y-%m-%d').date())
    if status:
        query = query.filter_by(status=AttendanceStatus(status))
    
    pagination = query.order_by(Attendance.attendance_date.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'success': True,
        'data': [a.to_dict() for a in pagination.items],
        'total': pagination.total,
        'page': page,
        'per_page': per_page
    })


@child_bp.route('/attendances/<int:attendance_id>/check-out', methods=['POST'])
def check_out(attendance_id):
    attendance = Attendance.query.get_or_404(attendance_id)
    data = request.get_json()
    
    if attendance.check_out_time:
        return jsonify({'success': False, 'message': '已签出'}), 400
    
    attendance.check_out_time = datetime.now().time()
    if data.get('check_out_by'):
        attendance.check_out_by = data.get('check_out_by')
    
    db.session.commit()
    return jsonify({'success': True, 'data': attendance.to_dict(), 'message': '签出成功'})


@child_bp.route('/attendances/today', methods=['GET'])
def get_today_attendances():
    today = date.today()
    class_id = request.args.get('class_id', type=int)
    
    query = Attendance.query.filter_by(attendance_date=today)
    
    if class_id:
        query = query.join(Child).filter(Child.class_id == class_id)
    
    attendances = query.all()
    
    present_count = sum(1 for a in attendances if a.status == AttendanceStatus.PRESENT)
    absent_count = sum(1 for a in attendances if a.status == AttendanceStatus.ABSENT)
    checked_out_count = sum(1 for a in attendances if a.check_out_time)
    
    return jsonify({
        'success': True,
        'data': {
            'date': today.isoformat(),
            'total': len(attendances),
            'present': present_count,
            'absent': absent_count,
            'checked_out': checked_out_count,
            'attendances': [a.to_dict() for a in attendances]
        }
    })
