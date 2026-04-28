from datetime import datetime, date, time, timedelta
from flask import current_app
from app import db
from app.models.notification import Notification, NotificationType, NotificationPriority, Todo, TodoStatus, NotificationTemplate
from app.models.user import User
from app.models.child import Child, Attendance, ChildStatus
from app.models.health import Vaccination
from app.models.finance import FeeAccount, FeeStatus, Semester


class NotificationService:
    
    @staticmethod
    def create_notification(user_id, notification_type, title, content, 
                           related_type=None, related_id=None, 
                           priority=NotificationPriority.NORMAL,
                           scheduled_send_time=None):
        notification = Notification(
            user_id=user_id,
            type=NotificationType(notification_type),
            priority=priority,
            title=title,
            content=content,
            related_type=related_type,
            related_id=related_id,
            scheduled_send_time=scheduled_send_time
        )
        
        db.session.add(notification)
        db.session.commit()
        
        return notification
    
    @staticmethod
    def send_pickup_reminders():
        from app.config import Config
        
        today = date.today()
        now = datetime.now().time()
        
        target_time = time(Config.PICKUP_REMINDER_HOUR, Config.PICKUP_REMINDER_MINUTE)
        
        if now < target_time:
            return [], '未到提醒时间'
        
        children = Child.query.filter_by(status=ChildStatus.ACTIVE).all()
        
        reminders_sent = []
        
        for child in children:
            attendance = Attendance.query.filter_by(
                child_id=child.id,
                attendance_date=today,
                check_out_time=None
            ).first()
            
            if not attendance or not attendance.check_in_time:
                continue
            
            if child.parent_id:
                existing = Notification.query.filter(
                    Notification.user_id == child.parent_id,
                    Notification.type == NotificationType.PICKUP_REMINDER,
                    db.func.date(Notification.created_at) == today
                ).first()
                
                if not existing:
                    title = f"【接送提醒：{child.name}"
                    content = f"您的孩子{child.name}今日已入园，现在是放学时间，请及时接送。\n入园时间：{attendance.check_in_time}"
                    
                    notification = NotificationService.create_notification(
                        user_id=child.parent_id,
                        notification_type='pickup_reminder',
                        title=title,
                        content=content,
                        related_type='child',
                        related_id=child.id,
                        priority=NotificationPriority.HIGH
                    )
                    
                    reminders_sent.append({
                        'child_id': child.id,
                        'child_name': child.name,
                        'parent_id': child.parent_id,
                        'notification_id': notification.id
                    })
        
        return reminders_sent, f'已发送 {len(reminders_sent)} 条接送提醒'
    
    @staticmethod
    def send_vaccine_reminders():
        from app.config import Config
        
        today = date.today()
        reminder_days = Config.VACCINE_REMINDER_DAYS
        reminder_date = today + timedelta(days=reminder_days)
        
        vaccinations = Vaccination.query.filter(
            Vaccination.next_due_date >= today,
            Vaccination.next_due_date <= reminder_date,
            Vaccination.administered == False
        ).all()
        
        reminders_sent = []
        
        for v in vaccinations:
            child = Child.query.get(v.child_id)
            if not child or not child.parent_id:
                continue
            
            existing = Notification.query.filter(
                Notification.user_id == child.parent_id,
                Notification.type == NotificationType.VACCINE_REMINDER,
                Notification.related_id == v.id,
                db.func.date(Notification.created_at) == today
            ).first()
            
            if existing:
                continue
            
            days_until = (v.next_due_date - today).days
            title = f"【疫苗提醒】{child.name}的疫苗即将到期"
            content = f"您的孩子{child.name}的{v.vaccine_name}疫苗将于{v.next_due_date}到期（还有{days_until}天），请及时带孩子接种。"
            
            notification = NotificationService.create_notification(
                user_id=child.parent_id,
                notification_type='vaccine_reminder',
                title=title,
                content=content,
                related_type='vaccination',
                related_id=v.id,
                priority=NotificationPriority.HIGH
            )
            
            reminders_sent.append({
                'child_id': child.id,
                'child_name': child.name,
                'vaccine_name': v.vaccine_name,
                'due_date': v.next_due_date.isoformat() if v.next_due_date else None,
                'days_until': days_until,
                'notification_id': notification.id
            })
        
        return reminders_sent, f'已发送 {len(reminders_sent)} 条疫苗到期提醒'
    
    @staticmethod
    def send_fee_reminders():
        active_semester = Semester.query.filter_by(is_active=True).first()
        if not active_semester:
            return [], '无当前学期'
        
        overdue_accounts = FeeAccount.query.filter(
            FeeAccount.semester_id == active_semester.id,
            FeeAccount.balance < 0
        ).all()
        
        reminders_sent = []
        
        for account in overdue_accounts:
            child = Child.query.get(account.child_id)
            if not child or not child.parent_id:
                continue
            
            existing = Notification.query.filter(
                Notification.user_id == child.parent_id,
                Notification.type == NotificationType.FEE_REMINDER,
                db.func.date(Notification.created_at) == date.today()
            ).first()
            
            if existing:
                continue
            
            overdue_amount = abs(float(account.balance))
            is_overdue = account.status == FeeStatus.OVERDUE
            
            if is_overdue:
                title = f"【紧急提醒】{child.name}欠费已禁止入园"
                content = f"您的孩子{child.name}因欠费已被禁止入园。\n当前欠费金额：¥{overdue_amount:.2f}\n请尽快缴费以恢复孩子的入园资格。"
                priority = NotificationPriority.URGENT
            else:
                title = f"【缴费提醒】{child.name}费用余额不足"
                content = f"您的孩子{child.name}的费用账户余额不足。\n当前余额：¥{float(account.balance):.2f}\n请及时缴费，避免影响孩子入园。"
                priority = NotificationPriority.HIGH
            
            notification = NotificationService.create_notification(
                user_id=child.parent_id,
                notification_type='fee_reminder',
                title=title,
                content=content,
                related_type='fee_account',
                related_id=account.id,
                priority=priority
            )
            
            reminders_sent.append({
                'child_id': child.id,
                'child_name': child.name,
                'overdue_amount': overdue_amount,
                'is_overdue': is_overdue,
                'notification_id': notification.id
            })
        
        return reminders_sent, f'已发送 {len(reminders_sent)} 条费用提醒'
    
    @staticmethod
    def send_achievement_notification(achievement, action='approved', user_id=None):
        child = Child.query.get(achievement.child_id)
        if not child:
            return None
        
        if action == 'submitted':
            title = f"【新成果】{child.name}有新的成长成果待审核"
            content = f"教师提交了{child.name}的新成长成果：{achievement.title}\n请及时审核。"
            admins = User.query.filter_by(role='admin').all()
            for admin in admins:
                NotificationService.create_notification(
                    user_id=admin.id,
                    notification_type='approval_notice',
                    title=title,
                    content=content,
                    related_type='achievement',
                    related_id=achievement.id,
                    priority=NotificationPriority.NORMAL
                )
        
        elif action == 'approved' and child.parent_id:
            title = f"【成果通过】{child.name}的成长成果已审核通过"
            content = f"您的孩子{child.name}的成长成果：{achievement.title}已通过审核并入档。\n快去查看吧！"
            NotificationService.create_notification(
                user_id=child.parent_id,
                notification_type='achievement_notice',
                title=title,
                content=content,
                related_type='achievement',
                related_id=achievement.id,
                priority=NotificationPriority.NORMAL
            )
        
        elif action == 'rejected' and child.parent_id:
            title = f"【成果驳回】{child.name}的成长成果审核未通过"
            content = f"您的孩子{child.name}的成长成果：{achievement.title}审核未通过。\n如有疑问，请联系老师了解详情。"
            NotificationService.create_notification(
                user_id=child.parent_id,
                notification_type='achievement_notice',
                title=title,
                content=content,
                related_type='achievement',
                related_id=achievement.id,
                priority=NotificationPriority.NORMAL
            )
        
        return True
    
    @staticmethod
    def get_unread_count(user_id):
        return Notification.query.filter_by(
            user_id=user_id,
            is_read=False
        ).count()
    
    @staticmethod
    def get_pending_todos(user_id=None):
        query = Todo.query.filter(
            Todo.status.in_([TodoStatus.PENDING, TodoStatus.IN_PROGRESS])
        )
        if user_id:
            query = query.filter_by(assignee_id=user_id)
        return query.order_by(Todo.due_date.asc()).all()
    
    @staticmethod
    def create_todo(title, description, assignee_id, creator_id=None,
                      due_date=None, due_time=None, priority=NotificationPriority.NORMAL,
                      related_type=None, related_id=None):
        todo = Todo(
            title=title,
            description=description,
            priority=priority,
            status=TodoStatus.PENDING,
            due_date=due_date,
            due_time=due_time,
            assignee_id=assignee_id,
            creator_id=creator_id,
            related_type=related_type,
            related_id=related_id
        )
        
        db.session.add(todo)
        db.session.commit()
        
        return todo
