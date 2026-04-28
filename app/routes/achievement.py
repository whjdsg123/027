from datetime import datetime, date
from flask import Blueprint, request, jsonify
from app import db
from app.models.achievement import (
    Achievement, AchievementAttachment, AchievementReview,
    AchievementType, AchievementStatus, ReviewStatus, DuplicateCheckResult
)
from app.models.child import Child
from app.models.user import User, Teacher
from app.services.notification_service import NotificationService
from app.config import Config

achievement_bp = Blueprint('achievement', __name__)


@achievement_bp.route('/achievements', methods=['GET'])
def get_achievements():
    child_id = request.args.get('child_id', type=int)
    teacher_id = request.args.get('teacher_id', type=int)
    status = request.args.get('status')
    type_filter = request.args.get('type')
    duplicate_status = request.args.get('duplicate_status')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    query = Achievement.query
    
    if child_id:
        query = query.filter_by(child_id=child_id)
    if teacher_id:
        query = query.filter_by(teacher_id=teacher_id)
    if status:
        query = query.filter_by(status=AchievementStatus(status))
    if type_filter:
        query = query.filter_by(type=AchievementType(type_filter))
    if duplicate_status:
        query = query.filter_by(duplicate_check_status=DuplicateCheckResult(duplicate_status))
    
    pagination = query.order_by(Achievement.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'success': True,
        'data': [a.to_dict() for a in pagination.items],
        'total': pagination.total,
        'page': page,
        'per_page': per_page
    })


@achievement_bp.route('/achievements/<int:achievement_id>', methods=['GET'])
def get_achievement(achievement_id):
    achievement = Achievement.query.get_or_404(achievement_id)
    
    data = achievement.to_dict()
    data['attachments'] = [att.to_dict() for att in achievement.attachments]
    data['reviews'] = [r.to_dict() for r in achievement.reviews]
    
    return jsonify({'success': True, 'data': data})


@achievement_bp.route('/achievements', methods=['POST'])
def create_achievement():
    data = request.get_json()
    
    child = Child.query.get(data.get('child_id'))
    if not child:
        return jsonify({'success': False, 'message': '幼儿不存在'}), 404
    
    teacher = Teacher.query.get(data.get('teacher_id'))
    if not teacher:
        return jsonify({'success': False, 'message': '教师不存在'}), 404
    
    achievement_no = data.get('achievement_no') or f"ACH{datetime.now().strftime('%Y%m%d%H%M%S')}"
    
    achievement = Achievement(
        achievement_no=achievement_no,
        child_id=data['child_id'],
        teacher_id=data['teacher_id'],
        type=AchievementType(data['type']),
        title=data['title'],
        description=data.get('description'),
        keywords=data.get('keywords'),
        achievement_date=datetime.strptime(data['achievement_date'], '%Y-%m-%d').date() if data.get('achievement_date') else date.today(),
        location=data.get('location'),
        status=AchievementStatus.DRAFT,
        notes=data.get('notes')
    )
    
    db.session.add(achievement)
    db.session.commit()
    
    return jsonify({'success': True, 'data': achievement.to_dict(), 'message': '成果创建成功'}), 201


@achievement_bp.route('/achievements/<int:achievement_id>', methods=['PUT'])
def update_achievement(achievement_id):
    achievement = Achievement.query.get_or_404(achievement_id)
    data = request.get_json()
    
    if achievement.status not in [AchievementStatus.DRAFT, AchievementStatus.REJECTED]:
        return jsonify({'success': False, 'message': '只能编辑草稿或被驳回的成果'}), 400
    
    for key in ['title', 'description', 'keywords', 'location', 'notes']:
        if key in data:
            setattr(achievement, key, data[key])
    
    if 'type' in data:
        achievement.type = AchievementType(data['type'])
    if 'achievement_date' in data and data['achievement_date']:
        achievement.achievement_date = datetime.strptime(data['achievement_date'], '%Y-%m-%d').date()
    
    db.session.commit()
    return jsonify({'success': True, 'data': achievement.to_dict(), 'message': '成果更新成功'})


@achievement_bp.route('/achievements/<int:achievement_id>/submit', methods=['POST'])
def submit_achievement(achievement_id):
    achievement = Achievement.query.get_or_404(achievement_id)
    
    if achievement.status != AchievementStatus.DRAFT:
        return jsonify({'success': False, 'message': '只能提交草稿状态的成果'}), 400
    
    duplicate_result = achievement.check_duplicate(
        threshold_high=Config.ACHIEVEMENT_DUPLICATE_THRESHOLD_HIGH,
        threshold_medium=Config.ACHIEVEMENT_DUPLICATE_THRESHOLD_MEDIUM
    )
    
    achievement.status = AchievementStatus.PENDING_REVIEW
    achievement.submit_time = datetime.utcnow()
    
    db.session.commit()
    
    NotificationService.send_achievement_notification(achievement, action='submitted')
    
    return jsonify({
        'success': True,
        'data': {
            'achievement': achievement.to_dict(),
            'duplicate_check': duplicate_result
        },
        'message': '成果已提交审核，查重完成'
    })


@achievement_bp.route('/achievements/<int:achievement_id>/check-duplicate', methods=['POST'])
def check_duplicate_achievement(achievement_id):
    achievement = Achievement.query.get_or_404(achievement_id)
    
    result = achievement.check_duplicate(
        threshold_high=Config.ACHIEVEMENT_DUPLICATE_THRESHOLD_HIGH,
        threshold_medium=Config.ACHIEVEMENT_DUPLICATE_THRESHOLD_MEDIUM
    )
    
    db.session.commit()
    
    return jsonify({
        'success': True,
        'data': {
            'achievement_id': achievement_id,
            'duplicate_check': result
        }
    })


@achievement_bp.route('/achievements/<int:achievement_id>/review', methods=['POST'])
def review_achievement(achievement_id):
    achievement = Achievement.query.get_or_404(achievement_id)
    data = request.get_json()
    
    if achievement.status != AchievementStatus.PENDING_REVIEW:
        return jsonify({'success': False, 'message': '只能审核待审核状态的成果'}), 400
    
    reviewer = User.query.get(data.get('reviewer_id'))
    if not reviewer:
        return jsonify({'success': False, 'message': '审核人不存在'}), 404
    
    review_status = ReviewStatus(data['status'])
    
    review = AchievementReview(
        achievement_id=achievement_id,
        reviewer_id=data['reviewer_id'],
        review_status=review_status,
        comment=data.get('comment'),
        is_final=True
    )
    
    if review_status == ReviewStatus.APPROVED:
        achievement.status = AchievementStatus.APPROVED
        achievement.review_time = datetime.utcnow()
        achievement.reviewed_by = data['reviewer_id']
        achievement.review_comment = data.get('comment')
        
        NotificationService.send_achievement_notification(achievement, action='approved')
    else:
        achievement.status = AchievementStatus.REJECTED
        achievement.review_time = datetime.utcnow()
        achievement.reviewed_by = data['reviewer_id']
        achievement.review_comment = data.get('comment')
        
        NotificationService.send_achievement_notification(achievement, action='rejected')
    
    db.session.add(review)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'data': {
            'achievement': achievement.to_dict(),
            'review': review.to_dict()
        },
        'message': '审核完成'
    })


@achievement_bp.route('/achievements/<int:achievement_id>/claim', methods=['POST'])
def claim_achievement(achievement_id):
    achievement = Achievement.query.get_or_404(achievement_id)
    data = request.get_json()
    
    if achievement.status != AchievementStatus.APPROVED:
        return jsonify({'success': False, 'message': '只能认领已审核通过的成果'}), 400
    
    if achievement.is_claimed:
        return jsonify({'success': False, 'message': '该成果已被认领'}), 400
    
    achievement.is_claimed = True
    achievement.claimed_by = data.get('claimed_by')
    achievement.claimed_time = datetime.utcnow()
    
    db.session.commit()
    
    return jsonify({'success': True, 'data': achievement.to_dict(), 'message': '成果认领成功'})


@achievement_bp.route('/achievements/pending-review', methods=['GET'])
def get_pending_review_achievements():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    pagination = Achievement.query.filter_by(
        status=AchievementStatus.PENDING_REVIEW
    ).order_by(Achievement.submit_time.asc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'success': True,
        'data': [a.to_dict() for a in pagination.items],
        'total': pagination.total,
        'page': page,
        'per_page': per_page
    })


@achievement_bp.route('/achievements/duplicates', methods=['GET'])
def get_duplicate_achievements():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    pagination = Achievement.query.filter(
        Achievement.duplicate_check_status != DuplicateCheckResult.NO_DUPLICATE
    ).order_by(Achievement.submit_time.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'success': True,
        'data': [a.to_dict() for a in pagination.items],
        'total': pagination.total,
        'page': page,
        'per_page': per_page
    })


@achievement_bp.route('/achievements/<int:achievement_id>/attachments', methods=['GET'])
def get_achievement_attachments(achievement_id):
    achievement = Achievement.query.get_or_404(achievement_id)
    return jsonify({
        'success': True,
        'data': [att.to_dict() for att in achievement.attachments]
    })


@achievement_bp.route('/achievements/<int:achievement_id>/attachments', methods=['POST'])
def add_achievement_attachment(achievement_id):
    achievement = Achievement.query.get_or_404(achievement_id)
    data = request.get_json()
    
    attachment = AchievementAttachment(
        achievement_id=achievement_id,
        file_name=data['file_name'],
        file_path=data['file_path'],
        file_type=data.get('file_type'),
        file_size=data.get('file_size'),
        is_primary=data.get('is_primary', False),
        sort_order=data.get('sort_order', 0)
    )
    
    db.session.add(attachment)
    db.session.commit()
    
    return jsonify({'success': True, 'data': attachment.to_dict(), 'message': '附件添加成功'}), 201


@achievement_bp.route('/achievements/<int:achievement_id>/attachments/<int:attachment_id>', methods=['DELETE'])
def delete_achievement_attachment(achievement_id, attachment_id):
    attachment = AchievementAttachment.query.filter_by(
        id=attachment_id,
        achievement_id=achievement_id
    ).first_or_404()
    
    db.session.delete(attachment)
    db.session.commit()
    
    return jsonify({'success': True, 'message': '附件删除成功'})


@achievement_bp.route('/statistics', methods=['GET'])
def get_achievement_statistics():
    child_id = request.args.get('child_id', type=int)
    teacher_id = request.args.get('teacher_id', type=int)
    
    query = Achievement.query
    
    if child_id:
        query = query.filter_by(child_id=child_id)
    if teacher_id:
        query = query.filter_by(teacher_id=teacher_id)
    
    achievements = query.all()
    
    total = len(achievements)
    draft_count = sum(1 for a in achievements if a.status == AchievementStatus.DRAFT)
    pending_count = sum(1 for a in achievements if a.status == AchievementStatus.PENDING_REVIEW)
    approved_count = sum(1 for a in achievements if a.status == AchievementStatus.APPROVED)
    rejected_count = sum(1 for a in achievements if a.status == AchievementStatus.REJECTED)
    
    duplicate_count = sum(1 for a in achievements if a.duplicate_check_status != DuplicateCheckResult.NO_DUPLICATE)
    
    type_counts = {}
    for a in achievements:
        type_val = a.type.value
        type_counts[type_val] = type_counts.get(type_val, 0) + 1
    
    return jsonify({
        'success': True,
        'data': {
            'total': total,
            'by_status': {
                'draft': draft_count,
                'pending_review': pending_count,
                'approved': approved_count,
                'rejected': rejected_count
            },
            'by_type': type_counts,
            'duplicate_count': duplicate_count
        }
    })
