from app import create_app, db
from app.models.user import User, Teacher, Class, UserRole
from app.models.child import Child, Gender, ChildStatus
from app.models.finance import FeeStandard, Semester, FeeType
from datetime import date
import os

app = create_app()

@app.cli.command('init-db')
def init_db():
    db.create_all()
    print('数据库表创建成功!')

@app.cli.command('seed-data')
def seed_data():
    if User.query.filter_by(username='admin').first():
        print('示例数据已存在，跳过')
        return
    
    admin = User(
        username='admin',
        email='admin@kindergarten.com',
        role=UserRole.ADMIN,
        name='园长',
        phone='13800000000'
    )
    admin.set_password('admin123')
    db.session.add(admin)
    
    teacher_user = User(
        username='teacher1',
        email='teacher1@kindergarten.com',
        role=UserRole.TEACHER,
        name='张老师',
        phone='13800000001'
    )
    teacher_user.set_password('teacher123')
    db.session.add(teacher_user)
    
    parent_user = User(
        username='parent1',
        email='parent1@example.com',
        role=UserRole.PARENT,
        name='李爸爸',
        phone='13800000002'
    )
    parent_user.set_password('parent123')
    db.session.add(parent_user)
    
    db.session.commit()
    
    teacher = Teacher(
        user_id=teacher_user.id,
        teacher_no='T2024001',
        position='主班教师',
        qualification='幼儿园高级教师',
        hire_date=date(2020, 9, 1)
    )
    db.session.add(teacher)
    db.session.commit()
    
    class1 = Class(
        class_name='小班(1)班',
        class_no='C2024001',
        level='小班',
        capacity=30,
        head_teacher_id=teacher.id
    )
    db.session.add(class1)
    
    spring_semester = Semester(
        name='2024年春季学期',
        start_date=date(2024, 2, 15),
        end_date=date(2024, 6, 30),
        is_active=False
    )
    db.session.add(spring_semester)
    
    autumn_semester = Semester(
        name='2024年秋季学期',
        start_date=date(2024, 9, 1),
        end_date=date(2025, 1, 15),
        is_active=True
    )
    db.session.add(autumn_semester)
    db.session.commit()
    
    care_fee = FeeStandard(
        fee_type=FeeType.CARE_FEE,
        name='保育费',
        amount=1500.00,
        class_level='小班',
        semester_id=autumn_semester.id
    )
    db.session.add(care_fee)
    
    meal_fee = FeeStandard(
        fee_type=FeeType.MEAL_FEE,
        name='伙食费',
        amount=800.00,
        class_level='小班',
        semester_id=autumn_semester.id
    )
    db.session.add(meal_fee)
    db.session.commit()
    
    child = Child(
        child_no='C20240001',
        name='李小明',
        gender=Gender.MALE,
        birth_date=date(2021, 5, 10),
        id_card='110101202105101234',
        class_id=class1.id,
        parent_id=parent_user.id,
        status=ChildStatus.ACTIVE,
        enrollment_date=date(2024, 9, 1),
        address='北京市朝阳区XX小区',
        emergency_contact='李妈妈',
        emergency_phone='13800000003',
        allergies='花生过敏'
    )
    db.session.add(child)
    db.session.commit()
    
    print('示例数据创建成功!')
    print('管理员账号: admin / admin123')
    print('教师账号: teacher1 / teacher123')
    print('家长账号: parent1 / parent123')

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
