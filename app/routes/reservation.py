from datetime import datetime, date
from flask import Blueprint, request, jsonify
from app import db
from app.models.reservation import Resource, Reservation, ResourceType, ReservationStatus
from app.models.user import User, Class, Teacher
from app.services.reservation_service import ReservationService

reservation_bp = Blueprint('reservation', __name__)


@reservation_bp.route('/resources', methods=['GET'])
def get_resources():
    resource_type = request.args.get('type')
    class_level = request.args.get('class_level')
    is_available = request.args.get('is_available', type=bool)
    
    query = Resource.query
    
    if resource_type:
        query = query.filter_by(type=ResourceType(resource_type))
    if class_level:
        query = query.filter(
            db.or_(
                Resource.class_level_required == None,
                Resource.class_level_required == class_level
            )
        )
    if is_available is not None:
        query = query.filter_by(is_available=is_available)
    
    resources = query.order_by(Resource.created_at.desc()).all()
    
    return jsonify({
        'success': True,
        'data': [r.to_dict() for r in resources]
    })


@reservation_bp.route('/resources/<int:resource_id>', methods=['GET'])
def get_resource(resource_id):
    resource = Resource.query.get_or_404(resource_id)
    return jsonify({'success': True, 'data': resource.to_dict()})


@reservation_bp.route('/resources', methods=['POST'])
def create_resource():
    data = request.get_json()
    
    resource_no = data.get('resource_no') or f"RES{datetime.now().strftime('%Y%m%d%H%M%S')}"
    
    resource = Resource(
        resource_no=resource_no,
        name=data['name'],
        type=ResourceType(data['type']),
        location=data.get('location'),
        capacity=data.get('capacity', 1),
        class_level_required=data.get('class_level_required'),
        is_available=data.get('is_available', True),
        description=data.get('description')
    )
    
    db.session.add(resource)
    db.session.commit()
    
    return jsonify({'success': True, 'data': resource.to_dict(), 'message': '资源创建成功'}), 201


@reservation_bp.route('/resources/<int:resource_id>', methods=['PUT'])
def update_resource(resource_id):
    resource = Resource.query.get_or_404(resource_id)
    data = request.get_json()
    
    for key in ['name', 'location', 'description']:
        if key in data:
            setattr(resource, key, data[key])
    
    if 'type' in data:
        resource.type = ResourceType(data['type'])
    if 'capacity' in data:
        resource.capacity = data['capacity']
    if 'class_level_required' in data:
        resource.class_level_required = data['class_level_required']
    if 'is_available' in data:
        resource.is_available = data['is_available']
    
    db.session.commit()
    return jsonify({'success': True, 'data': resource.to_dict(), 'message': '资源更新成功'})


@reservation_bp.route('/resources/<int:resource_id>', methods=['DELETE'])
def delete_resource(resource_id):
    resource = Resource.query.get_or_404(resource_id)
    resource.is_available = False
    db.session.commit()
    return jsonify({'success': True, 'message': '资源已禁用'})


@reservation_bp.route('/resources/<int:resource_id>/check-availability', methods=['GET'])
def check_resource_availability(resource_id):
    start_time_str = request.args.get('start_time')
    end_time_str = request.args.get('end_time')
    exclude_reservation_id = request.args.get('exclude_reservation_id', type=int)
    
    if not start_time_str or not end_time_str:
        return jsonify({'success': False, 'message': '请提供开始和结束时间'}), 400
    
    try:
        start_time = datetime.fromisoformat(start_time_str)
        end_time = datetime.fromisoformat(end_time_str)
    except ValueError:
        return jsonify({'success': False, 'message': '时间格式错误，应使用ISO格式'}), 400
    
    result = ReservationService.check_resource_availability(
        resource_id=resource_id,
        start_time=start_time,
        end_time=end_time,
        exclude_reservation_id=exclude_reservation_id
    )
    
    return jsonify({'success': True, 'data': result})


@reservation_bp.route('/resources/<int:resource_id>/check-eligibility', methods=['GET'])
def check_class_level_eligibility(resource_id):
    class_id = request.args.get('class_id', type=int)
    
    if not class_id:
        return jsonify({'success': False, 'message': '请提供class_id'}), 400
    
    result = ReservationService.check_class_level_eligibility(
        resource_id=resource_id,
        class_id=class_id
    )
    
    return jsonify({'success': True, 'data': result})


@reservation_bp.route('/resources/available', methods=['GET'])
def get_available_resources():
    resource_type = request.args.get('type')
    class_level = request.args.get('class_level')
    start_time_str = request.args.get('start_time')
    end_time_str = request.args.get('end_time')
    
    start_time = None
    end_time = None
    
    if start_time_str and end_time_str:
        try:
            start_time = datetime.fromisoformat(start_time_str)
            end_time = datetime.fromisoformat(end_time_str)
        except ValueError:
            return jsonify({'success': False, 'message': '时间格式错误'}), 400
    
    resources = ReservationService.get_available_resources(
        resource_type=resource_type,
        class_level=class_level,
        start_time=start_time,
        end_time=end_time
    )
    
    return jsonify({'success': True, 'data': resources})


@reservation_bp.route('/reservations', methods=['GET'])
def get_reservations():
    resource_id = request.args.get('resource_id', type=int)
    requester_id = request.args.get('requester_id', type=int)
    class_id = request.args.get('class_id', type=int)
    status = request.args.get('status')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    query = Reservation.query
    
    if resource_id:
        query = query.filter_by(resource_id=resource_id)
    if requester_id:
        query = query.filter_by(requester_id=requester_id)
    if class_id:
        query = query.filter_by(class_id=class_id)
    if status:
        query = query.filter_by(status=ReservationStatus(status))
    if start_date:
        query = query.filter(Reservation.start_time >= datetime.fromisoformat(start_date))
    if end_date:
        query = query.filter(Reservation.start_time <= datetime.fromisoformat(end_date))
    
    pagination = query.order_by(Reservation.start_time.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'success': True,
        'data': [r.to_dict() for r in pagination.items],
        'total': pagination.total,
        'page': page,
        'per_page': per_page
    })


@reservation_bp.route('/reservations/<int:reservation_id>', methods=['GET'])
def get_reservation(reservation_id):
    reservation = Reservation.query.get_or_404(reservation_id)
    return jsonify({'success': True, 'data': reservation.to_dict()})


@reservation_bp.route('/reservations', methods=['POST'])
def create_reservation():
    data = request.get_json()
    
    resource = Resource.query.get(data.get('resource_id'))
    if not resource:
        return jsonify({'success': False, 'message': '资源不存在'}), 404
    
    requester = User.query.get(data.get('requester_id'))
    if not requester:
        return jsonify({'success': False, 'message': '请求人不存在'}), 404
    
    try:
        start_time = datetime.fromisoformat(data['start_time'])
        end_time = datetime.fromisoformat(data['end_time'])
    except (KeyError, ValueError):
        return jsonify({'success': False, 'message': '请提供有效的开始和结束时间'}), 400
    
    if start_time >= end_time:
        return jsonify({'success': False, 'message': '结束时间必须晚于开始时间'}), 400
    
    reservation, message = ReservationService.create_reservation(
        resource_id=data['resource_id'],
        requester_id=data['requester_id'],
        start_time=start_time,
        end_time=end_time,
        class_id=data.get('class_id'),
        purpose=data.get('purpose'),
        notes=data.get('notes')
    )
    
    if not reservation:
        return jsonify({'success': False, 'message': message}), 400
    
    return jsonify({'success': True, 'data': reservation.to_dict(), 'message': message}), 201


@reservation_bp.route('/reservations/<int:reservation_id>', methods=['PUT'])
def update_reservation(reservation_id):
    reservation = Reservation.query.get_or_404(reservation_id)
    data = request.get_json()
    
    if reservation.status not in [ReservationStatus.PENDING, ReservationStatus.CONFIRMED]:
        return jsonify({'success': False, 'message': '只能编辑待确认或已确认的预约'}), 400
    
    for key in ['purpose', 'notes']:
        if key in data:
            setattr(reservation, key, data[key])
    
    if 'start_time' in data and data['start_time']:
        reservation.start_time = datetime.fromisoformat(data['start_time'])
    if 'end_time' in data and data['end_time']:
        reservation.end_time = datetime.fromisoformat(data['end_time'])
    
    db.session.commit()
    return jsonify({'success': True, 'data': reservation.to_dict(), 'message': '预约更新成功'})


@reservation_bp.route('/reservations/<int:reservation_id>/confirm', methods=['POST'])
def confirm_reservation(reservation_id):
    data = request.get_json()
    
    success, message = ReservationService.confirm_reservation(
        reservation_id=reservation_id,
        confirmer_id=data.get('confirmer_id')
    )
    
    if not success:
        return jsonify({'success': False, 'message': message}), 400
    
    reservation = Reservation.query.get(reservation_id)
    return jsonify({'success': True, 'data': reservation.to_dict(), 'message': message})


@reservation_bp.route('/reservations/<int:reservation_id>/check-in', methods=['POST'])
def check_in_reservation(reservation_id):
    data = request.get_json()
    
    check_in_time = None
    if data.get('check_in_time'):
        check_in_time = datetime.fromisoformat(data['check_in_time'])
    
    success, message = ReservationService.check_in(
        reservation_id=reservation_id,
        check_in_time=check_in_time
    )
    
    if not success:
        return jsonify({'success': False, 'message': message}), 400
    
    reservation = Reservation.query.get(reservation_id)
    return jsonify({'success': True, 'data': reservation.to_dict(), 'message': message})


@reservation_bp.route('/reservations/<int:reservation_id>/check-out', methods=['POST'])
def check_out_reservation(reservation_id):
    data = request.get_json()
    
    check_out_time = None
    if data.get('check_out_time'):
        check_out_time = datetime.fromisoformat(data['check_out_time'])
    
    success, message = ReservationService.check_out(
        reservation_id=reservation_id,
        check_out_time=check_out_time
    )
    
    if not success:
        return jsonify({'success': False, 'message': message}), 400
    
    reservation = Reservation.query.get(reservation_id)
    return jsonify({'success': True, 'data': reservation.to_dict(), 'message': message})


@reservation_bp.route('/reservations/<int:reservation_id>/cancel', methods=['POST'])
def cancel_reservation(reservation_id):
    data = request.get_json()
    
    success, message = ReservationService.cancel_reservation(
        reservation_id=reservation_id,
        cancelled_by_id=data.get('cancelled_by_id'),
        reason=data.get('reason')
    )
    
    if not success:
        return jsonify({'success': False, 'message': message}), 400
    
    reservation = Reservation.query.get(reservation_id)
    return jsonify({'success': True, 'data': reservation.to_dict(), 'message': message})


@reservation_bp.route('/reservations/today', methods=['GET'])
def get_today_reservations():
    today = date.today()
    resource_id = request.args.get('resource_id', type=int)
    status = request.args.get('status')
    
    query = Reservation.query.filter(
        db.func.date(Reservation.start_time) == today
    )
    
    if resource_id:
        query = query.filter_by(resource_id=resource_id)
    if status:
        query = query.filter_by(status=ReservationStatus(status))
    
    reservations = query.order_by(Reservation.start_time.asc()).all()
    
    return jsonify({
        'success': True,
        'data': {
            'date': today.isoformat(),
            'count': len(reservations),
            'reservations': [r.to_dict() for r in reservations]
        }
    })


@reservation_bp.route('/resources/<int:resource_id>/usage-report', methods=['GET'])
def get_resource_usage_report(resource_id):
    start_date_str = request.args.get('start_date')
    end_date_str = request.args.get('end_date')
    
    start_date = None
    end_date = None
    
    if start_date_str:
        start_date = datetime.fromisoformat(start_date_str)
    if end_date_str:
        end_date = datetime.fromisoformat(end_date_str)
    
    report, error = ReservationService.get_resource_usage_report(
        resource_id=resource_id,
        start_date=start_date,
        end_date=end_date
    )
    
    if error:
        return jsonify({'success': False, 'message': error}), 404
    
    return jsonify({'success': True, 'data': report})


@reservation_bp.route('/statistics', methods=['GET'])
def get_reservation_statistics():
    resource_type = request.args.get('type')
    start_date_str = request.args.get('start_date')
    end_date_str = request.args.get('end_date')
    
    query = Reservation.query
    
    if resource_type:
        query = query.join(Resource).filter(Resource.type == ResourceType(resource_type))
    if start_date_str:
        query = query.filter(Reservation.start_time >= datetime.fromisoformat(start_date_str))
    if end_date_str:
        query = query.filter(Reservation.start_time <= datetime.fromisoformat(end_date_str))
    
    reservations = query.all()
    
    total = len(reservations)
    pending_count = sum(1 for r in reservations if r.status == ReservationStatus.PENDING)
    confirmed_count = sum(1 for r in reservations if r.status == ReservationStatus.CONFIRMED)
    checked_in_count = sum(1 for r in reservations if r.status == ReservationStatus.CHECKED_IN)
    completed_count = sum(1 for r in reservations if r.status == ReservationStatus.COMPLETED)
    cancelled_count = sum(1 for r in reservations if r.status == ReservationStatus.CANCELLED)
    
    total_duration = sum(r.actual_duration_minutes or 0 for r in reservations if r.status == ReservationStatus.COMPLETED)
    
    return jsonify({
        'success': True,
        'data': {
            'total': total,
            'by_status': {
                'pending': pending_count,
                'confirmed': confirmed_count,
                'checked_in': checked_in_count,
                'completed': completed_count,
                'cancelled': cancelled_count
            },
            'total_duration_minutes': total_duration,
            'avg_duration_minutes': round(total_duration / completed_count, 2) if completed_count > 0 else 0
        }
    })
