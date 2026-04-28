from datetime import datetime, date, timedelta
from decimal import Decimal
from app import db
from app.models.reservation import Resource, Reservation, ResourceType, ReservationStatus
from app.models.user import Class, User, Teacher
from app.models.child import Child


class ReservationService:
    
    @staticmethod
    def check_class_level_eligibility(resource_id, class_id):
        resource = Resource.query.get(resource_id)
        if not resource:
            return {
                'eligible': False,
                'reason': '资源不存在'
            }
        
        if not resource.class_level_required:
            return {
                'eligible': True,
                'reason': '该资源不限制班级等级'
            }
        
        class_info = Class.query.get(class_id)
        if not class_info:
            return {
                'eligible': False,
                'reason': '班级不存在'
            }
        
        if resource.class_level_required == class_info.level:
            return {
                'eligible': True,
                'reason': '班级等级符合要求',
                'resource_level': resource.class_level_required,
                'class_level': class_info.level
            }
        else:
            return {
                'eligible': False,
                'reason': f'该资源仅对{resource.class_level_required}开放，当前班级为{class_info.level}',
                'resource_level': resource.class_level_required,
                'class_level': class_info.level
            }
    
    @staticmethod
    def check_resource_availability(resource_id, start_time, end_time, exclude_reservation_id=None):
        resource = Resource.query.get(resource_id)
        if not resource:
            return {
                'available': False,
                'reason': '资源不存在'
            }
        
        if not resource.is_available:
            return {
                'available': False,
                'reason': '资源当前不可用'
            }
        
        query = Reservation.query.filter(
            Reservation.resource_id == resource_id,
            Reservation.status.notin_([ReservationStatus.CANCELLED, ReservationStatus.COMPLETED]),
            Reservation.start_time < end_time,
            Reservation.end_time > start_time
        )
        
        if exclude_reservation_id:
            query = query.filter(Reservation.id != exclude_reservation_id)
        
        conflicting_reservations = query.all()
        
        if conflicting_reservations:
            conflicts = []
            for r in conflicting_reservations:
                conflicts.append({
                    'reservation_id': r.id,
                    'reservation_no': r.reservation_no,
                    'class_name': r.class_info.class_name if r.class_info else None,
                    'start_time': r.start_time.isoformat() if r.start_time else None,
                    'end_time': r.end_time.isoformat() if r.end_time else None,
                    'requester_name': r.requester.name if r.requester else None
                })
            
            return {
                'available': False,
                'reason': '资源在该时间段已被预约',
                'conflicts': conflicts
            }
        
        return {
            'available': True,
            'reason': '资源可用'
        }
    
    @staticmethod
    def create_reservation(resource_id, requester_id, start_time, end_time,
                          class_id=None, purpose=None, notes=None):
        resource = Resource.query.get(resource_id)
        if not resource:
            return None, '资源不存在'
        
        if class_id:
            eligibility = ReservationService.check_class_level_eligibility(resource_id, class_id)
            if not eligibility['eligible']:
                return None, eligibility['reason']
        
        availability = ReservationService.check_resource_availability(
            resource_id, start_time, end_time
        )
        if not availability['available']:
            return None, availability['reason']
        
        reservation_no = f"RES{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        reservation = Reservation(
            reservation_no=reservation_no,
            resource_id=resource_id,
            class_id=class_id,
            requester_id=requester_id,
            purpose=purpose,
            start_time=start_time,
            end_time=end_time,
            status=ReservationStatus.PENDING,
            notes=notes
        )
        
        db.session.add(reservation)
        db.session.commit()
        
        return reservation, '预约创建成功，请等待确认'
    
    @staticmethod
    def confirm_reservation(reservation_id, confirmer_id=None):
        reservation = Reservation.query.get(reservation_id)
        if not reservation:
            return False, '预约不存在'
        
        if reservation.status != ReservationStatus.PENDING:
            return False, '预约状态不正确，无法确认'
        
        reservation.status = ReservationStatus.CONFIRMED
        
        db.session.commit()
        
        return True, '预约已确认'
    
    @staticmethod
    def check_in(reservation_id, check_in_time=None):
        reservation = Reservation.query.get(reservation_id)
        if not reservation:
            return False, '预约不存在'
        
        if reservation.status != ReservationStatus.CONFIRMED:
            return False, '预约未确认，无法签到'
        
        now = datetime.now()
        actual_check_in = check_in_time or now
        
        if actual_check_in < reservation.start_time - timedelta(minutes=15):
            return False, '签到时间过早，请在预约开始前15分钟内签到'
        
        reservation.status = ReservationStatus.CHECKED_IN
        reservation.check_in_time = actual_check_in
        
        db.session.commit()
        
        return True, f'签到成功，签到时间：{actual_check_in.strftime("%Y-%m-%d %H:%M")}'
    
    @staticmethod
    def check_out(reservation_id, check_out_time=None):
        reservation = Reservation.query.get(reservation_id)
        if not reservation:
            return False, '预约不存在'
        
        if reservation.status != ReservationStatus.CHECKED_IN:
            return False, '未签到，无法签出'
        
        actual_check_out = check_out_time or datetime.now()
        
        duration = reservation.calculate_duration() if reservation.check_in_time else 0
        
        reservation.status = ReservationStatus.COMPLETED
        reservation.check_out_time = actual_check_out
        reservation.actual_duration_minutes = reservation.calculate_duration()
        
        db.session.commit()
        
        return True, f'签出成功，实际使用时长：{reservation.actual_duration_minutes}分钟'
    
    @staticmethod
    def cancel_reservation(reservation_id, cancelled_by_id=None, reason=None):
        reservation = Reservation.query.get(reservation_id)
        if not reservation:
            return False, '预约不存在'
        
        if reservation.status in [ReservationStatus.CANCELLED, ReservationStatus.COMPLETED]:
            return False, '预约已取消或完成'
        
        reservation.status = ReservationStatus.CANCELLED
        reservation.notes = (reservation.notes or '') + f'\n取消原因：{reason}' if reason else reservation.notes
        
        db.session.commit()
        
        return True, '预约已取消'
    
    @staticmethod
    def get_resource_usage_report(resource_id, start_date=None, end_date=None):
        resource = Resource.query.get(resource_id)
        if not resource:
            return None, '资源不存在'
        
        query = Reservation.query.filter(
            Reservation.resource_id == resource_id,
            Reservation.status.notin_([ReservationStatus.CANCELLED])
        )
        
        if start_date:
            query = query.filter(Reservation.start_time >= start_date)
        if end_date:
            query = query.filter(Reservation.start_time <= end_date)
        
        reservations = query.order_by(Reservation.start_time).all()
        
        total_reservations = len(reservations)
        total_duration = sum(r.actual_duration_minutes or 0 for r in reservations if r.status == ReservationStatus.COMPLETED)
        completed_count = sum(1 for r in reservations if r.status == ReservationStatus.COMPLETED)
        cancelled_count = sum(1 for r in reservations if r.status == ReservationStatus.CANCELLED)
        
        report = {
            'resource_id': resource.id,
            'resource_name': resource.name,
            'resource_type': resource.type.value,
            'total_reservations': total_reservations,
            'completed_count': completed_count,
            'cancelled_count': cancelled_count,
            'total_duration_minutes': total_duration,
            'reservations': [r.to_dict() for r in reservations]
        }
        
        return report, None
    
    @staticmethod
    def get_available_resources(resource_type=None, class_level=None, 
                               start_time=None, end_time=None):
        query = Resource.query.filter_by(is_available=True)
        
        if resource_type:
            query = query.filter_by(type=ResourceType(resource_type))
        
        resources = query.all()
        
        available_resources = []
        
        for resource in resources:
            if class_level and resource.class_level_required:
                if resource.class_level_required != class_level:
                    continue
            
            if start_time and end_time:
                availability = ReservationService.check_resource_availability(
                    resource.id, start_time, end_time
                )
                if not availability['available']:
                    continue
            
            resource_dict = resource.to_dict()
            resource_dict['class_level_required'] = resource.class_level_required
            available_resources.append(resource_dict)
        
        return available_resources
