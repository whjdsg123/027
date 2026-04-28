from datetime import datetime
from flask import Flask, jsonify, request
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_cors import CORS
from app.config import Config

db = SQLAlchemy()
migrate = Migrate()


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    db.init_app(app)
    migrate.init_app(app, db)
    CORS(app)
    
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
    
    return app
