from datetime import datetime
from flask import Flask, jsonify, request
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_cors import CORS
from flask_mail import Mail
from flask_apscheduler import APScheduler
from app.config import Config

db = SQLAlchemy()
migrate = Migrate()
mail = Mail()
scheduler = APScheduler()


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    db.init_app(app)
    migrate.init_app(app, db)
    CORS(app)
    mail.init_app(app)
    
    if not scheduler.running:
        scheduler.init_app(app)
        scheduler.start()
    
    from app.routes.auth import auth_bp
    from app.routes.child import child_bp
    from app.routes.health import health_bp
    from app.routes.finance import finance_bp
    from app.routes.course import course_bp
    from app.routes.achievement import achievement_bp
    from app.routes.reservation import reservation_bp
    from app.routes.notification import notification_bp
    
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(child_bp, url_prefix='/api/child')
    app.register_blueprint(health_bp, url_prefix='/api/health')
    app.register_blueprint(finance_bp, url_prefix='/api/finance')
    app.register_blueprint(course_bp, url_prefix='/api/course')
    app.register_blueprint(achievement_bp, url_prefix='/api/achievement')
    app.register_blueprint(reservation_bp, url_prefix='/api/reservation')
    app.register_blueprint(notification_bp, url_prefix='/api/notification')
    
    @app.route('/')
    def index():
        return jsonify({
            'message': '幼儿园管理系统 API',
            'version': '1.0.0',
            'features': {
                '欠费禁入园': '已实现 - check_child_can_attend',
                '成果查重': '已实现 - Achievement.check_duplicate',
                '预约等级校验': '已实现 - ReservationService.check_class_level_eligibility',
                '自动提醒推送': '已实现 - 定时任务',
                '邮件发送': '已实现 - Flask-Mail集成'
            },
            'endpoints': {
                'auth': '/api/auth',
                'child': '/api/child',
                'health': '/api/health',
                'finance': '/api/finance',
                'course': '/api/course',
                'achievement': '/api/achievement',
                'reservation': '/api/reservation',
                'notification': '/api/notification'
            }
        })
    
    @app.errorhandler(404)
    def not_found_error(error):
        return jsonify({'success': False, 'message': '资源不存在'}), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return jsonify({'success': False, 'message': '服务器内部错误'}), 500
    
    with app.app_context():
        setup_scheduled_tasks(app)
    
    return app


def setup_scheduled_tasks(app):
    from app.services.notification_service import NotificationService
    from app.services.finance_service import FinanceService
    
    if scheduler.running:
        return
    
    @scheduler.task('cron', id='daily_fee_consumption', hour='0', minute='1')
    def daily_fee_consumption():
        with app.app_context():
            try:
                count = FinanceService.daily_fee_consumption()
                app.logger.info(f'每日费用消耗任务完成，处理了 {count} 条记录')
            except Exception as e:
                app.logger.error(f'每日费用消耗任务失败: {str(e)}')
    
    @scheduler.task('cron', id='check_overdue_accounts', hour='1', minute='0')
    def check_overdue_accounts():
        with app.app_context():
            try:
                overdue_list = FinanceService.check_overdue_accounts()
                if overdue_list:
                    app.logger.info(f'检测到 {len(overdue_list)} 个欠费账户')
                    NotificationService.send_fee_reminders()
            except Exception as e:
                app.logger.error(f'欠费检查任务失败: {str(e)}')
    
    @scheduler.task('cron', id='send_vaccine_reminders', hour='8', minute='0')
    def send_vaccine_reminders():
        with app.app_context():
            try:
                reminders, message = NotificationService.send_vaccine_reminders()
                app.logger.info(f'{message}，共 {len(reminders)} 条')
            except Exception as e:
                app.logger.error(f'疫苗提醒任务失败: {str(e)}')
    
    @scheduler.task('cron', id='send_pickup_reminders', hour='16', minute='0')
    def send_pickup_reminders():
        with app.app_context():
            try:
                reminders, message = NotificationService.send_pickup_reminders()
                app.logger.info(f'{message}，共 {len(reminders)} 条')
            except Exception as e:
                app.logger.error(f'接送提醒任务失败: {str(e)}')
    
    @scheduler.task('cron', id='send_fee_reminders', hour='9', minute='0')
    def send_fee_reminders():
        with app.app_context():
            try:
                reminders, message = NotificationService.send_fee_reminders()
                app.logger.info(f'{message}，共 {len(reminders)} 条')
            except Exception as e:
                app.logger.error(f'费用提醒任务失败: {str(e)}')
    
    app.logger.info('定时任务已配置')
