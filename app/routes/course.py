from datetime import datetime, date, time
from flask import Blueprint, request, jsonify
from app import db
from app.models.course import (
    Course, CourseSchedule, Enrollment, CourseAttendance, CourseMaterial,
    CourseStatus, EnrollmentStatus, DayOfWeek
)
from app.models.child import Child
from app.models.user import Teacher, Class

course_bp = Blueprint('course', __name__)


@course_bp.route('/courses', methods=['GET'])
def get_courses():
    teacher_id = request.args.get('teacher_id', type=int)
    class_level = request.args.get('class_level')
    course_type = request.args.get('type')
    status = request.args.get('status')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    query = Course.query
    
    if teacher_id:
        query = query.filter_by(teacher_id=teacher_id)
    if class_level:
        query = query.filter_by(class_level=class_level)
    if course_type:
        query = query.filter_by(course_type=course_type)
    if status:
        query = query.filter_by(status=CourseStatus(status))
    
    pagination = query.order_by(Course.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'success': True,
        'data': [c.to_dict() for c in pagination.items],
        'total': pagination.total,
        'page': page,
        'per_page': per_page
    })


@course_bp.route('/courses/<int:course_id>', methods=['GET'])
def get_course(course_id):
    course = Course.query.get_or_404(course_id)
    
    course_data = course.to_dict()
    course_data['schedules'] = [s.to_dict() for s in course.schedules]
    course_data['materials'] = [m.to_dict() for m in course.materials]
    
    return jsonify({'success': True, 'data': course_data})


@course_bp.route('/courses', methods=['POST'])
def create_course():
    data = request.get_json()
    
    if data.get('teacher_id'):
        teacher = Teacher.query.get(data.get('teacher_id'))
        if not teacher:
            return jsonify({'success': False, 'message': '教师不存在'}), 404
    
    course_no = data.get('course_no') or f"CRS{datetime.now().strftime('%Y%m%d%H%M%S')}"
    
    course = Course(
        course_no=course_no,
        name=data['name'],
        description=data.get('description'),
        course_type=data.get('course_type'),
        class_level=data.get('class_level'),
        teacher_id=data.get('teacher_id'),
        max_students=data.get('max_students', 30),
        current_students=0,
        start_date=datetime.strptime(data['start_date'], '%Y-%m-%d').date() if data.get('start_date') else None,
        end_date=datetime.strptime(data['end_date'], '%Y-%m-%d').date() if data.get('end_date') else None,
        status=CourseStatus.DRAFT,
        location=data.get('location'),
        materials=data.get('materials'),
        notes=data.get('notes')
    )
    
    db.session.add(course)
    db.session.commit()
    
    return jsonify({'success': True, 'data': course.to_dict(), 'message': '课程创建成功'}), 201


@course_bp.route('/courses/<int:course_id>', methods=['PUT'])
def update_course(course_id):
    course = Course.query.get_or_404(course_id)
    data = request.get_json()
    
    for key in ['name', 'description', 'course_type', 'class_level', 'location', 'materials', 'notes', 'max_students']:
        if key in data:
            setattr(course, key, data[key])
    
    if 'teacher_id' in data:
        course.teacher_id = data['teacher_id']
    if 'start_date' in data and data['start_date']:
        course.start_date = datetime.strptime(data['start_date'], '%Y-%m-%d').date()
    if 'end_date' in data and data['end_date']:
        course.end_date = datetime.strptime(data['end_date'], '%Y-%m-%d').date()
    if 'status' in data:
        course.status = CourseStatus(data['status'])
    
    db.session.commit()
    
    return jsonify({'success': True, 'data': course.to_dict(), 'message': '课程更新成功'})


@course_bp.route('/courses/<int:course_id>', methods=['DELETE'])
def delete_course(course_id):
    course = Course.query.get_or_404(course_id)
    
    if course.current_students > 0:
        return jsonify({'success': False, 'message': '课程还有学生，无法删除'}), 400
    
    course.status = CourseStatus.CANCELLED
    db.session.commit()
    
    return jsonify({'success': True, 'message': '课程已取消'})


@course_bp.route('/courses/<int:course_id>/schedules', methods=['GET'])
def get_course_schedules(course_id):
    course = Course.query.get_or_404(course_id)
    return jsonify({
        'success': True,
        'data': [s.to_dict() for s in course.schedules]
    })


@course_bp.route('/courses/<int:course_id>/schedules', methods=['POST'])
def add_course_schedule(course_id):
    course = Course.query.get_or_404(course_id)
    data = request.get_json()
    
    try:
        start_time = datetime.strptime(data['start_time'], '%H:%M').time()
        end_time = datetime.strptime(data['end_time'], '%H:%M').time()
    except (KeyError, ValueError):
        return jsonify({'success': False, 'message': '请提供有效的开始和结束时间 (HH:MM)'}), 400
    
    schedule = CourseSchedule(
        course_id=course_id,
        day_of_week=DayOfWeek(data['day_of_week']),
        start_time=start_time,
        end_time=end_time,
        location=data.get('location'),
        notes=data.get('notes')
    )
    
    db.session.add(schedule)
    db.session.commit()
    
    return jsonify({'success': True, 'data': schedule.to_dict(), 'message': '课程时间添加成功'}), 201


@course_bp.route('/courses/<int:course_id>/schedules/<int:schedule_id>', methods=['DELETE'])
def delete_course_schedule(course_id, schedule_id):
    schedule = CourseSchedule.query.filter_by(
        id=schedule_id,
        course_id=course_id
    ).first_or_404()
    
    db.session.delete(schedule)
    db.session.commit()
    
    return jsonify({'success': True, 'message': '课程时间已删除'})


@course_bp.route('/courses/<int:course_id>/enrollments', methods=['GET'])
def get_course_enrollments(course_id):
    course = Course.query.get_or_404(course_id)
    
    enrollments = Enrollment.query.filter_by(course_id=course_id).all()
    
    return jsonify({
        'success': True,
        'data': {
            'course': course.to_dict(),
            'enrollments': [e.to_dict() for e in enrollments],
            'count': len(enrollments)
        }
    })


@course_bp.route('/courses/<int:course_id>/enroll', methods=['POST'])
def enroll_student(course_id):
    course = Course.query.get_or_404(course_id)
    data = request.get_json()
    
    child = Child.query.get(data.get('child_id'))
    if not child:
        return jsonify({'success': False, 'message': '幼儿不存在'}), 404
    
    existing = Enrollment.query.filter_by(
        course_id=course_id,
        child_id=data.get('child_id')
    ).first()
    
    if existing and existing.status != EnrollmentStatus.DROPPED:
        return jsonify({'success': False, 'message': '该幼儿已报名此课程'}), 400
    
    if course.current_students >= course.max_students:
        return jsonify({'success': False, 'message': '课程已满'}), 400
    
    enrollment = Enrollment(
        course_id=course_id,
        child_id=data.get('child_id'),
        enrollment_date=date.today(),
        status=EnrollmentStatus.ENROLLED,
        progress=0,
        attendance_count=0,
        notes=data.get('notes')
    )
    
    course.current_students += 1
    
    db.session.add(enrollment)
    db.session.commit()
    
    return jsonify({'success': True, 'data': enrollment.to_dict(), 'message': '报名成功'}), 201


@course_bp.route('/courses/<int:course_id>/enrollments/<int:enrollment_id>', methods=['PUT'])
def update_enrollment(course_id, enrollment_id):
    enrollment = Enrollment.query.filter_by(
        id=enrollment_id,
        course_id=course_id
    ).first_or_404()
    data = request.get_json()
    
    if 'status' in data:
        new_status = EnrollmentStatus(data['status'])
        if enrollment.status == EnrollmentStatus.ENROLLED and new_status == EnrollmentStatus.DROPPED:
            course = Course.query.get(course_id)
            if course and course.current_students > 0:
                course.current_students -= 1
        
        enrollment.status = new_status
    
    for key in ['progress', 'grade', 'attendance_count', 'notes']:
        if key in data:
            setattr(enrollment, key, data[key])
    
    db.session.commit()
    
    return jsonify({'success': True, 'data': enrollment.to_dict(), 'message': '报名信息更新成功'})


@course_bp.route('/courses/<int:course_id>/attendance', methods=['POST'])
def record_attendance(course_id):
    course = Course.query.get_or_404(course_id)
    data = request.get_json()
    
    attendance_date = datetime.strptime(data['attendance_date'], '%Y-%m-%d').date() if data.get('attendance_date') else date.today()
    
    attendance_records = []
    enrollment_ids = data.get('enrollment_ids', [])
    
    for enrollment_id in enrollment_ids:
        enrollment = Enrollment.query.get(enrollment_id)
        if not enrollment or enrollment.course_id != course_id:
            continue
        
        existing = CourseAttendance.query.filter_by(
            enrollment_id=enrollment_id,
            attendance_date=attendance_date
        ).first()
        
        if existing:
            continue
        
        is_present = data.get(f'is_present_{enrollment_id}', True)
        
        attendance = CourseAttendance(
            enrollment_id=enrollment_id,
            course_id=course_id,
            child_id=enrollment.child_id,
            attendance_date=attendance_date,
            is_present=is_present,
            notes=data.get(f'notes_{enrollment_id}')
        )
        
        if is_present:
            enrollment.attendance_count += 1
        
        db.session.add(attendance)
        attendance_records.append(attendance)
    
    db.session.commit()
    
    return jsonify({
        'success': True,
        'data': {
            'count': len(attendance_records),
            'attendance_date': attendance_date.isoformat()
        },
        'message': f'已记录 {len(attendance_records)} 条考勤记录'
    })


@course_bp.route('/courses/<int:course_id>/attendance', methods=['GET'])
def get_course_attendance(course_id):
    course = Course.query.get_or_404(course_id)
    attendance_date = request.args.get('attendance_date')
    child_id = request.args.get('child_id', type=int)
    
    query = CourseAttendance.query.filter_by(course_id=course_id)
    
    if attendance_date:
        query = query.filter_by(attendance_date=datetime.strptime(attendance_date, '%Y-%m-%d').date())
    if child_id:
        query = query.filter_by(child_id=child_id)
    
    attendances = query.order_by(CourseAttendance.attendance_date.desc()).all()
    
    return jsonify({
        'success': True,
        'data': [a.to_dict() for a in attendances]
    })


@course_bp.route('/courses/<int:course_id>/materials', methods=['GET'])
def get_course_materials(course_id):
    course = Course.query.get_or_404(course_id)
    
    materials = CourseMaterial.query.filter_by(
        course_id=course_id,
        is_visible=True
    ).order_by(CourseMaterial.sort_order.asc()).all()
    
    return jsonify({
        'success': True,
        'data': [m.to_dict() for m in materials]
    })


@course_bp.route('/courses/<int:course_id>/materials', methods=['POST'])
def add_course_material(course_id):
    course = Course.query.get_or_404(course_id)
    data = request.get_json()
    
    material = CourseMaterial(
        course_id=course_id,
        title=data['title'],
        description=data.get('description'),
        file_name=data.get('file_name'),
        file_path=data.get('file_path'),
        file_type=data.get('file_type'),
        file_size=data.get('file_size'),
        week_number=data.get('week_number'),
        sort_order=data.get('sort_order', 0),
        is_visible=data.get('is_visible', True)
    )
    
    db.session.add(material)
    db.session.commit()
    
    return jsonify({'success': True, 'data': material.to_dict(), 'message': '教材添加成功'}), 201


@course_bp.route('/courses/<int:course_id>/materials/<int:material_id>', methods=['DELETE'])
def delete_course_material(course_id, material_id):
    material = CourseMaterial.query.filter_by(
        id=material_id,
        course_id=course_id
    ).first_or_404()
    
    db.session.delete(material)
    db.session.commit()
    
    return jsonify({'success': True, 'message': '教材已删除'})


@course_bp.route('/my-courses', methods=['GET'])
def get_my_courses():
    teacher_id = request.args.get('teacher_id', type=int)
    child_id = request.args.get('child_id', type=int)
    status = request.args.get('status')
    
    query = Course.query
    
    if teacher_id:
        query = query.filter_by(teacher_id=teacher_id)
    if child_id:
        enrollments = Enrollment.query.filter_by(child_id=child_id)
        if status:
            enrollments = enrollments.filter_by(status=EnrollmentStatus(status))
        course_ids = [e.course_id for e in enrollments]
        query = query.filter(Course.id.in_(course_ids))
    elif status:
        query = query.filter_by(status=CourseStatus(status))
    
    courses = query.order_by(Course.start_date.desc()).all()
    
    return jsonify({
        'success': True,
        'data': [c.to_dict() for c in courses]
    })


@course_bp.route('/statistics', methods=['GET'])
def get_course_statistics():
    teacher_id = request.args.get('teacher_id', type=int)
    
    query = Course.query
    if teacher_id:
        query = query.filter_by(teacher_id=teacher_id)
    
    courses = query.all()
    
    total_courses = len(courses)
    draft_count = sum(1 for c in courses if c.status == CourseStatus.DRAFT)
    published_count = sum(1 for c in courses if c.status == CourseStatus.PUBLISHED)
    archived_count = sum(1 for c in courses if c.status == CourseStatus.ARCHIVED)
    cancelled_count = sum(1 for c in courses if c.status == CourseStatus.CANCELLED)
    
    total_students = sum(c.current_students for c in courses)
    max_capacity = sum(c.max_students for c in courses)
    occupancy_rate = round(total_students / max_capacity * 100, 2) if max_capacity > 0 else 0
    
    return jsonify({
        'success': True,
        'data': {
            'total_courses': total_courses,
            'by_status': {
                'draft': draft_count,
                'published': published_count,
                'archived': archived_count,
                'cancelled': cancelled_count
            },
            'total_students': total_students,
            'max_capacity': max_capacity,
            'occupancy_rate': occupancy_rate
        }
    })
