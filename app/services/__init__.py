from datetime import datetime, date, timedelta
from flask import Blueprint, request, jsonify
from app import db
from app.models.notification import Notification, Todo, NotificationType, NotificationPriority, TodoStatus
from app.models.child import Child
from app.models.user import User

notification_bp = Blueprint('notification', __name__)


@notification_bp.route('/notifications', methods=['GET'])
def get_notifications():
    user_id = request.args.get('user_id', type=int)
    is_read = request.args.get('is_read', type=bool)
    type_filter = request.args.get('type')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    query = Notification.query
    if user_id:
        query = query.filter_by(user_id=user_id)
    if is_read is not None:
        query = query.filter_by(is_read=is_read)
    if type_filter:
        query = query.filter_by(type=NotificationType(type_filter))
    
    pagination = query.order_by(Notification.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'success': True,
        'data': [n.to_dict() for n in pagination.items],
        'total': pagination.total,
        'unread_count': Notification.query.filter_by(user_id=user_id, is_read=False).count() if user_id else 0
    })


@notification_bp.route('/notifications/<int:notification_id>', methods=['GET'])
def get_notification(notification_id):
    notification = Notification.query.get_or_404(notification_id)
    notification.is_read = True
    db.session.commit()
    return jsonify({'success': True, 'data': notification.to_dict()})


@notification_bp.route('/notifications/<int:notification_id>/read', methods=['POST'])
def mark_as_read(notification_id):
    notification = Notification.query.get_or_404(notification_id)
    notification.is_read = True
    db.session.commit()
    return jsonify({'success': True, 'message': '已标记为已读'})


@notification_bp.route('/notifications/read-all', methods=['POST'])
def mark_all_as_read():
    data = request.get_json()
    user_id = data.get('user_id')
    
    if not user_id:
        return jsonify({'success': False, 'message': '请提供user_id'}), 400
    
    notifications = Notification.query.filter_by(user_id=user_id, is_read=False).all()
    for n in notifications:
        n.is_read = True
    db.session.commit()
    
    return jsonify({'success': True, 'message': f'已标记 {len(notifications)} 条通知为已读'})


@notification_bp.route('/notifications', methods=['POST'])
def create_notification():
    data = request.get_json()
    
    user = User.query.get(data.get('user_id'))
    if not user:
        return jsonify({'success': False, 'message': '用户不存在'}), 404
    
    notification = Notification(
        user_id=data['user_id'],
        type=NotificationType(data['type']),
        priority=NotificationPriority(data.get('priority', 'normal')),
        title=data['title'],
        content=data.get('content'),
        related_type=data.get('related_type'),
        related_id=data.get('related_id'),
        link_url=data.get('link_url')
    )
    
    db.session.add(notification)
    db.session.commit()
    
    return jsonify({'success': True, 'data': notification.to_dict(), 'message': '通知创建成功'}), 201


@notification_bp.route('/todos', methods=['GET'])
def get_todos():
    user_id = request.args.get('user_id', type=int)
    status = request.args.get('status')
    is_overdue = request.args.get('is_overdue', type=bool)
    
    query = Todo.query
    if user_id:
        query = query.filter_by(assignee_id=user_id)
    if status:
        query = query.filter_by(status=TodoStatus(status))
    if is_overdue:
        query = query.filter(Todo.due_date < date.today(), Todo.status != TodoStatus.COMPLETED)
    
    todos = query.order_by(Todo.due_date.asc(), Todo.priority.desc()).all()
    return jsonify({'success': True, 'data': [t.to_dict() for t in todos]})


@notification_bp.route('/todos', methods=['POST'])
def create_todo():
    data = request.get_json()
    
    assignee = User.query.get(data.get('assignee_id'))
    if not assignee:
        return jsonify({'success': False, 'message': '用户不存在'}), 404
    
    todo = Todo(
        title=data['title'],
        description=data.get('description'),
        priority=NotificationPriority(data.get('priority', 'normal')),
        status=TodoStatus.PENDING,
        due_date=datetime.strptime(data['due_date'], '%Y-%m-%d').date() if data.get('due_date') else None,
        assignee_id=data['assignee_id'],
        creator_id=data.get('creator_id'),
        related_type=data.get('related_type'),
        related_id=data.get('related_id')
    )
    
    db.session.add(todo)
    db.session.commit()
    
    return jsonify({'success': True, 'data': todo.to_dict(), 'message': '待办创建成功'}), 201


@notification_bp.route('/todos/<int:todo_id>', methods=['PUT'])
def update_todo(todo_id):
    todo = Todo.query.get_or_404(todo_id)
    data = request.get_json()
    
    if 'status' in data:
        todo.status = TodoStatus(data['status'])
    if 'priority' in data:
        todo.priority = NotificationPriority(data['priority'])
    if 'title' in data:
        todo.title = data['title']
    if 'description' in data:
        todo.description = data['description']
    if 'due_date' in data and data['due_date']:
        todo.due_date = datetime.strptime(data['due_date'], '%Y-%m-%d').date()
    
    db.session.commit()
    return jsonify({'success': True, 'data': todo.to_dict(), 'message': '待办更新成功'})


@notification_bp.route('/todos/<int:todo_id>/complete', methods=['POST'])
def complete_todo(todo_id):
    todo = Todo.query.get_or_404(todo_id)
    todo.status = TodoStatus.COMPLETED
    todo.completed_at = datetime.utcnow()
    db.session.commit()
    return jsonify({'success': True, 'data': todo.to_dict(), 'message': '待办已完成'})


@notification_bp.route('/reminders/pickup', methods=['GET'])
def get_pickup_reminders():
    today = date.today()
    now = datetime.now().time()
    
    reminders = []
    children = Child.query.filter_by(status=ChildStatus.ACTIVE).all()
    
    for child in children:
        attendance = Attendance.query.filter_by(
            child_id=child.id,
            attendance_date=today,
            check_out_time=None
        ).first()
        
        if attendance and attendance.check_in_time:
            if now >= time(16, 0) and now <= time(18, 0):
                reminders.append({
                    'child_id': child.id,
                    'child_name': child.name,
                    'parent_name': child.parent.name if child.parent else None,
                    'parent_phone': child.parent.phone if child.parent else None,
                    'check_in_time': str(attendance.check_in_time),
                    'reminder_time': '放学接送时间'
                })
    
    return jsonify({'success': True, 'data': reminders})


from app.models.child import Child, Attendance, ChildStatus
from datetime import time

@notification_bp.route('/reminders/vaccines', methods=['GET'])
def get_vaccine_reminders():
    from app.models.health import Vaccination
    
    today = date.today()
    next_week = today + timedelta(days=7)
    
    vaccinations = Vaccination.query.filter(
        Vaccination.next_due_date >= today,
        Vaccination.next_due_date <= next_week,
        Vaccination.administered == False
    ).all()
    
    reminders = [{
        'child_id': v.child_id,
        'child_name': v.child.name if v.child else None,
        'vaccine_name': v.vaccine_name,
        'due_date': v.next_due_date.isoformat() if v.next_due_date else None,
        'days_until_due': (v.next_due_date - today).days if v.next_due_date else None
    } for v in vaccinations]
    
    return jsonify({'success': True, 'data': reminders})


@notification_bp.route('/reminders/overdue-fees', methods=['GET'])
def get_overdue_fee_reminders():
    from app.models.finance import FeeAccount, FeeStatus
    
    overdue_accounts = FeeAccount.query.filter(
        FeeAccount.status == FeeStatus.OVERDUE,
        FeeAccount.balance > 0
    ).all()
    
    reminders = [{
        'child_id': fa.child_id,
        'child_name': fa.child.name if fa.child else None,
        'overdue_amount': float(fa.balance),
        'last_payment_date': fa.last_payment_date.isoformat() if fa.last_payment_date else None,
        'overdue_days': (date.today() - fa.last_payment_date).days if fa.last_payment_date else None
    } for fa in overdue_accounts]
    
    return jsonify({'success': True, 'data': reminders})
