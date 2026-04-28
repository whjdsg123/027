from datetime import datetime, date
from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from app import db
from app.models.user import User, Teacher, Class, UserRole

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    
    if User.query.filter_by(username=data['username']).first():
        return jsonify({'success': False, 'message': '用户名已存在'}), 400
    
    if User.query.filter_by(email=data['email']).first():
        return jsonify({'success': False, 'message': '邮箱已存在'}), 400
    
    user = User(
        username=data['username'],
        email=data['email'],
        role=UserRole(data['role']),
        name=data['name'],
        phone=data.get('phone'),
        is_active=True
    )
    user.set_password(data['password'])
    
    db.session.add(user)
    db.session.commit()
    
    if user.role == UserRole.TEACHER:
        teacher_no = data.get('teacher_no') or f"TCH{datetime.now().strftime('%Y%m%d%H%M%S')}"
        teacher = Teacher(
            user_id=user.id,
            teacher_no=teacher_no,
            position=data.get('position'),
            qualification=data.get('qualification')
        )
        if data.get('hire_date'):
            teacher.hire_date = datetime.strptime(data['hire_date'], '%Y-%m-%d').date()
        db.session.add(teacher)
        db.session.commit()
    
    return jsonify({
        'success': True,
        'data': user.to_dict(),
        'message': '注册成功'
    }), 201


@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    
    user = User.query.filter_by(username=data.get('username')).first()
    if not user:
        user = User.query.filter_by(email=data.get('username')).first()
    
    if not user or not user.check_password(data.get('password')):
        return jsonify({'success': False, 'message': '用户名或密码错误'}), 401
    
    if not user.is_active:
        return jsonify({'success': False, 'message': '账户已被禁用'}), 403
    
    access_token = create_access_token(identity=user.id)
    
    user_data = user.to_dict()
    
    if user.role == UserRole.TEACHER and user.teacher_profile:
        user_data['teacher_profile'] = user.teacher_profile.to_dict()
    
    return jsonify({
        'success': True,
        'data': {
            'access_token': access_token,
            'user': user_data
        },
        'message': '登录成功'
    })


@auth_bp.route('/profile', methods=['GET'])
@jwt_required()
def get_profile():
    user_id = get_jwt_identity()
    user = User.query.get_or_404(user_id)
    
    user_data = user.to_dict()
    
    if user.role == UserRole.TEACHER and user.teacher_profile:
        user_data['teacher_profile'] = user.teacher_profile.to_dict()
    
    return jsonify({'success': True, 'data': user_data})


@auth_bp.route('/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    user_id = get_jwt_identity()
    user = User.query.get_or_404(user_id)
    data = request.get_json()
    
    for key in ['name', 'phone']:
        if key in data:
            setattr(user, key, data[key])
    
    if 'password' in data and data['password']:
        user.set_password(data['password'])
    
    db.session.commit()
    
    return jsonify({'success': True, 'data': user.to_dict(), 'message': '个人信息更新成功'})


@auth_bp.route('/users', methods=['GET'])
@jwt_required()
def get_users():
    role = request.args.get('role')
    is_active = request.args.get('is_active', type=bool)
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    query = User.query
    
    if role:
        query = query.filter_by(role=UserRole(role))
    if is_active is not None:
        query = query.filter_by(is_active=is_active)
    
    pagination = query.order_by(User.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'success': True,
        'data': [u.to_dict() for u in pagination.items],
        'total': pagination.total,
        'page': page,
        'per_page': per_page
    })


@auth_bp.route('/users/<int:user_id>', methods=['GET'])
@jwt_required()
def get_user(user_id):
    user = User.query.get_or_404(user_id)
    user_data = user.to_dict()
    
    if user.role == UserRole.TEACHER and user.teacher_profile:
        user_data['teacher_profile'] = user.teacher_profile.to_dict()
    
    return jsonify({'success': True, 'data': user_data})


@auth_bp.route('/users/<int:user_id>', methods=['PUT'])
@jwt_required()
def update_user(user_id):
    user = User.query.get_or_404(user_id)
    data = request.get_json()
    
    for key in ['name', 'phone', 'email']:
        if key in data:
            setattr(user, key, data[key])
    
    if 'role' in data:
        user.role = UserRole(data['role'])
    if 'is_active' in data:
        user.is_active = data['is_active']
    if 'password' in data and data['password']:
        user.set_password(data['password'])
    
    db.session.commit()
    
    return jsonify({'success': True, 'data': user.to_dict(), 'message': '用户信息更新成功'})


@auth_bp.route('/teachers', methods=['GET'])
def get_teachers():
    class_id = request.args.get('class_id', type=int)
    
    query = Teacher.query.join(User).filter(User.is_active == True)
    
    teachers = query.order_by(Teacher.teacher_no.asc()).all()
    
    result = []
    for t in teachers:
        t_dict = t.to_dict()
        t_dict['user'] = t.user.to_dict() if t.user else None
        result.append(t_dict)
    
    return jsonify({'success': True, 'data': result})


@auth_bp.route('/teachers/<int:teacher_id>', methods=['GET'])
def get_teacher(teacher_id):
    teacher = Teacher.query.get_or_404(teacher_id)
    
    result = teacher.to_dict()
    result['user'] = teacher.user.to_dict() if teacher.user else None
    
    return jsonify({'success': True, 'data': result})


@auth_bp.route('/classes', methods=['GET'])
def get_classes():
    level = request.args.get('level')
    head_teacher_id = request.args.get('head_teacher_id', type=int)
    
    query = Class.query
    
    if level:
        query = query.filter_by(level=level)
    if head_teacher_id:
        query = query.filter_by(head_teacher_id=head_teacher_id)
    
    classes = query.order_by(Class.class_no.asc()).all()
    
    return jsonify({'success': True, 'data': [c.to_dict() for c in classes]})


@auth_bp.route('/classes/<int:class_id>', methods=['GET'])
def get_class(class_id):
    class_info = Class.query.get_or_404(class_id)
    return jsonify({'success': True, 'data': class_info.to_dict()})


@auth_bp.route('/classes', methods=['POST'])
def create_class():
    data = request.get_json()
    
    class_no = data.get('class_no') or f"CLS{datetime.now().strftime('%Y%m%d%H%M%S')}"
    
    class_info = Class(
        class_name=data['class_name'],
        class_no=class_no,
        level=data['level'],
        capacity=data.get('capacity', 30),
        current_count=0,
        head_teacher_id=data.get('head_teacher_id')
    )
    
    db.session.add(class_info)
    db.session.commit()
    
    return jsonify({'success': True, 'data': class_info.to_dict(), 'message': '班级创建成功'}), 201


@auth_bp.route('/classes/<int:class_id>', methods=['PUT'])
def update_class(class_id):
    class_info = Class.query.get_or_404(class_id)
    data = request.get_json()
    
    for key in ['class_name', 'level', 'capacity']:
        if key in data:
            setattr(class_info, key, data[key])
    
    if 'head_teacher_id' in data:
        class_info.head_teacher_id = data['head_teacher_id']
    
    db.session.commit()
    
    return jsonify({'success': True, 'data': class_info.to_dict(), 'message': '班级信息更新成功'})


@auth_bp.route('/classes/<int:class_id>', methods=['DELETE'])
def delete_class(class_id):
    class_info = Class.query.get_or_404(class_id)
    
    if class_info.current_count > 0:
        return jsonify({'success': False, 'message': '班级还有学生，无法删除'}), 400
    
    db.session.delete(class_info)
    db.session.commit()
    
    return jsonify({'success': True, 'message': '班级删除成功'})


@auth_bp.route('/classes/<int:class_id>/students', methods=['GET'])
def get_class_students(class_id):
    class_info = Class.query.get_or_404(class_id)
    
    from app.models.child import Child, ChildStatus
    
    students = Child.query.filter_by(
        class_id=class_id,
        status=ChildStatus.ACTIVE
    ).all()
    
    return jsonify({
        'success': True,
        'data': {
            'class': class_info.to_dict(),
            'students': [s.to_dict() for s in students],
            'count': len(students)
        }
    })


@auth_bp.route('/statistics', methods=['GET'])
def get_user_statistics():
    total_users = User.query.count()
    active_users = User.query.filter_by(is_active=True).count()
    
    admin_count = User.query.filter_by(role=UserRole.ADMIN).count()
    teacher_count = User.query.filter_by(role=UserRole.TEACHER).count()
    parent_count = User.query.filter_by(role=UserRole.PARENT).count()
    
    total_classes = Class.query.count()
    
    return jsonify({
        'success': True,
        'data': {
            'total_users': total_users,
            'active_users': active_users,
            'by_role': {
                'admin': admin_count,
                'teacher': teacher_count,
                'parent': parent_count
            },
            'total_classes': total_classes
        }
    })
