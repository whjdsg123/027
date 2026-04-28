import os
from datetime import timedelta


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'kindergarten-secret-key-2024'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///kindergarten.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY') or 'jwt-secret-key-2024'
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=24)
    
    MAIL_SERVER = os.environ.get('MAIL_SERVER') or 'smtp.gmail.com'
    MAIL_PORT = int(os.environ.get('MAIL_PORT') or 587)
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS', 'true').lower() == 'true'
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER') or 'noreply@kindergarten.com'
    MAIL_DEBUG = False
    
    UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), '..', 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'pdf', 'doc', 'docx'}
    
    SCHEDULER_API_ENABLED = True
    SCHEDULER_TIMEZONE = 'Asia/Shanghai'
    
    SMS_ACCESS_KEY_ID = os.environ.get('SMS_ACCESS_KEY_ID')
    SMS_ACCESS_KEY_SECRET = os.environ.get('SMS_ACCESS_KEY_SECRET')
    SMS_SIGN_NAME = os.environ.get('SMS_SIGN_NAME') or '幼儿园'
    SMS_TEMPLATE_CODE = os.environ.get('SMS_TEMPLATE_CODE')
    
    FEE_OVERDUE_DAYS = 7
    VACCINE_REMINDER_DAYS = 7
    PICKUP_REMINDER_HOUR = 16
    PICKUP_REMINDER_MINUTE = 0
    
    ACHIEVEMENT_DUPLICATE_THRESHOLD_HIGH = 0.8
    ACHIEVEMENT_DUPLICATE_THRESHOLD_MEDIUM = 0.5
