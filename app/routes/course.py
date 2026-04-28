from datetime import datetime, date
from flask import Blueprint, request, jsonify
from app import db
from app.models.health import HealthRecord, Vaccination, GrowthRecord, MedicalVisit, MedicalType
from app.models.child import Child

health_bp = Blueprint('health', __name__)


@health_bp.route('/records', methods=['GET'])
def get_health_records():
    child_id = request.args.get('child_id', type=int)
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    query = HealthRecord.query
    if child_id:
        query = query.filter_by(child_id=child_id)
    
    pagination = query.order_by(HealthRecord.record_date.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'success': True,
        'data': [record.to_dict() for record in pagination.items],
        'total': pagination.total,
        'page': page,
        'per_page': per_page
    })


@health_bp.route('/records/<int:record_id>', methods=['GET'])
def get_health_record(record_id):
    record = HealthRecord.query.get_or_404(record_id)
    return jsonify({'success': True, 'data': record.to_dict()})


@health_bp.route('/records', methods=['POST'])
def create_health_record():
    data = request.get_json()
    
    child = Child.query.get(data.get('child_id'))
    if not child:
        return jsonify({'success': False, 'message': '幼儿不存在'}), 404
    
    record = HealthRecord(
        child_id=data['child_id'],
        record_date=datetime.strptime(data['record_date'], '%Y-%m-%d').date() if data.get('record_date') else date.today(),
        medical_type=MedicalType(data['medical_type']),
        description=data.get('description'),
        diagnosis=data.get('diagnosis'),
        treatment=data.get('treatment'),
        doctor_name=data.get('doctor_name'),
        hospital=data.get('hospital'),
        notes=data.get('notes')
    )
    
    db.session.add(record)
    db.session.commit()
    
    return jsonify({'success': True, 'data': record.to_dict(), 'message': '健康记录创建成功'}), 201


@health_bp.route('/records/<int:record_id>', methods=['PUT'])
def update_health_record(record_id):
    record = HealthRecord.query.get_or_404(record_id)
    data = request.get_json()
    
    if 'medical_type' in data:
        record.medical_type = MedicalType(data['medical_type'])
    if 'description' in data:
        record.description = data['description']
    if 'diagnosis' in data:
        record.diagnosis = data['diagnosis']
    if 'treatment' in data:
        record.treatment = data['treatment']
    if 'doctor_name' in data:
        record.doctor_name = data['doctor_name']
    if 'hospital' in data:
        record.hospital = data['hospital']
    if 'notes' in data:
        record.notes = data['notes']
    
    db.session.commit()
    return jsonify({'success': True, 'data': record.to_dict(), 'message': '健康记录更新成功'})


@health_bp.route('/records/<int:record_id>', methods=['DELETE'])
def delete_health_record(record_id):
    record = HealthRecord.query.get_or_404(record_id)
    db.session.delete(record)
    db.session.commit()
    return jsonify({'success': True, 'message': '健康记录删除成功'})


@health_bp.route('/vaccinations', methods=['GET'])
def get_vaccinations():
    child_id = request.args.get('child_id', type=int)
    is_expiring_soon = request.args.get('is_expiring_soon', type=bool)
    is_overdue = request.args.get('is_overdue', type=bool)
    
    query = Vaccination.query
    if child_id:
        query = query.filter_by(child_id=child_id)
    if is_expiring_soon:
        today = date.today()
        query = query.filter(
            Vaccination.next_due_date >= today,
            Vaccination.next_due_date <= date(today.year, today.month + 1, today.day)
        )
    if is_overdue:
        query = query.filter(Vaccination.next_due_date < date.today())
    
    vaccinations = query.order_by(Vaccination.next_due_date.asc()).all()
    return jsonify({'success': True, 'data': [v.to_dict() for v in vaccinations]})


@health_bp.route('/vaccinations', methods=['POST'])
def create_vaccination():
    data = request.get_json()
    
    child = Child.query.get(data.get('child_id'))
    if not child:
        return jsonify({'success': False, 'message': '幼儿不存在'}), 404
    
    vaccination = Vaccination(
        child_id=data['child_id'],
        vaccine_name=data['vaccine_name'],
        vaccine_type=data.get('vaccine_type'),
        scheduled_date=datetime.strptime(data['scheduled_date'], '%Y-%m-%d').date() if data.get('scheduled_date') else None,
        administered_date=datetime.strptime(data['administered_date'], '%Y-%m-%d').date() if data.get('administered_date') else None,
        administered=data.get('administered', False),
        next_due_date=datetime.strptime(data['next_due_date'], '%Y-%m-%d').date() if data.get('next_due_date') else None,
        notes=data.get('notes')
    )
    
    db.session.add(vaccination)
    db.session.commit()
    
    return jsonify({'success': True, 'data': vaccination.to_dict(), 'message': '疫苗记录创建成功'}), 201


@health_bp.route('/vaccinations/<int:vaccination_id>', methods=['PUT'])
def update_vaccination(vaccination_id):
    vaccination = Vaccination.query.get_or_404(vaccination_id)
    data = request.get_json()
    
    for key in ['vaccine_name', 'vaccine_type', 'administered', 'notes']:
        if key in data:
            setattr(vaccination, key, data[key])
    
    for date_key in ['scheduled_date', 'administered_date', 'next_due_date']:
        if date_key in data and data[date_key]:
            setattr(vaccination, date_key, datetime.strptime(data[date_key], '%Y-%m-%d').date())
    
    db.session.commit()
    return jsonify({'success': True, 'data': vaccination.to_dict(), 'message': '疫苗记录更新成功'})


@health_bp.route('/growth-records', methods=['GET'])
def get_growth_records():
    child_id = request.args.get('child_id', type=int)
    if not child_id:
        return jsonify({'success': False, 'message': '请提供child_id'}), 400
    
    records = GrowthRecord.query.filter_by(child_id=child_id).order_by(GrowthRecord.record_date.desc()).all()
    return jsonify({'success': True, 'data': [r.to_dict() for r in records]})


@health_bp.route('/growth-records', methods=['POST'])
def create_growth_record():
    data = request.get_json()
    
    child = Child.query.get(data.get('child_id'))
    if not child:
        return jsonify({'success': False, 'message': '幼儿不存在'}), 404
    
    record = GrowthRecord(
        child_id=data['child_id'],
        record_date=datetime.strptime(data['record_date'], '%Y-%m-%d').date() if data.get('record_date') else date.today(),
        height=data.get('height'),
        weight=data.get('weight'),
        head_circumference=data.get('head_circumference'),
        bmi=data.get('bmi'),
        notes=data.get('notes')
    )
    
    db.session.add(record)
    db.session.commit()
    
    return jsonify({'success': True, 'data': record.to_dict(), 'message': '成长记录创建成功'}), 201


@health_bp.route('/medical-visits', methods=['GET'])
def get_medical_visits():
    child_id = request.args.get('child_id', type=int)
    is_return_visit = request.args.get('is_return_visit', type=bool)
    
    query = MedicalVisit.query
    if child_id:
        query = query.filter_by(child_id=child_id)
    if is_return_visit is not None:
        query = query.filter_by(is_return_visit=is_return_visit)
    
    visits = query.order_by(MedicalVisit.visit_date.desc()).all()
    return jsonify({'success': True, 'data': [v.to_dict() for v in visits]})


@health_bp.route('/medical-visits', methods=['POST'])
def create_medical_visit():
    data = request.get_json()
    
    child = Child.query.get(data.get('child_id'))
    if not child:
        return jsonify({'success': False, 'message': '幼儿不存在'}), 404
    
    visit = MedicalVisit(
        child_id=data['child_id'],
        visit_date=datetime.strptime(data['visit_date'], '%Y-%m-%d').date() if data.get('visit_date') else date.today(),
        hospital=data.get('hospital'),
        department=data.get('department'),
        doctor_name=data.get('doctor_name'),
        diagnosis=data.get('diagnosis'),
        prescription=data.get('prescription'),
        is_return_visit=data.get('is_return_visit', False),
        return_visit_date=datetime.strptime(data['return_visit_date'], '%Y-%m-%d').date() if data.get('return_visit_date') else None,
        notes=data.get('notes')
    )
    
    db.session.add(visit)
    db.session.commit()
    
    return jsonify({'success': True, 'data': visit.to_dict(), 'message': '就医记录创建成功'}), 201
