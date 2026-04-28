from datetime import datetime
from app import db
from enum import Enum
import hashlib


class AchievementType(Enum):
    ARTWORK = 'artwork'
    AWARD = 'award'
    HOMEWORK = 'homework'
    PERFORMANCE = 'performance'
    OTHER = 'other'


class AchievementStatus(Enum):
    DRAFT = 'draft'
    SUBMITTED = 'submitted'
    PENDING_REVIEW = 'pending_review'
    APPROVED = 'approved'
    REJECTED = 'rejected'
    PUBLISHED = 'published'


class ReviewStatus(Enum):
    PENDING = 'pending'
    APPROVED = 'approved'
    REJECTED = 'rejected'


class DuplicateCheckResult(Enum):
    NO_DUPLICATE = 'no_duplicate'
    POSSIBLE_DUPLICATE = 'possible_duplicate'
    HIGHLY_LIKELY_DUPLICATE = 'highly_likely_duplicate'


class Achievement(db.Model):
    __tablename__ = 'achievements'
    
    id = db.Column(db.Integer, primary_key=True)
    achievement_no = db.Column(db.String(30), unique=True, nullable=False)
    child_id = db.Column(db.Integer, db.ForeignKey('children.id'), nullable=False)
    teacher_id = db.Column(db.Integer, db.ForeignKey('teachers.id'), nullable=False)
    type = db.Column(db.Enum(AchievementType), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    keywords = db.Column(db.String(500))
    content_hash = db.Column(db.String(64))
    achievement_date = db.Column(db.Date)
    location = db.Column(db.String(100))
    status = db.Column(db.Enum(AchievementStatus), default=AchievementStatus.DRAFT)
    duplicate_check_status = db.Column(db.Enum(DuplicateCheckResult), default=DuplicateCheckResult.NO_DUPLICATE)
    duplicate_check_message = db.Column(db.Text)
    duplicate_of_id = db.Column(db.Integer, db.ForeignKey('achievements.id'))
    submit_time = db.Column(db.DateTime)
    review_time = db.Column(db.DateTime)
    reviewed_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    review_comment = db.Column(db.Text)
    publish_time = db.Column(db.DateTime)
    is_claimed = db.Column(db.Boolean, default=False)
    claimed_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    claimed_time = db.Column(db.DateTime)
    parent_notified = db.Column(db.Boolean, default=False)
    parent_notify_time = db.Column(db.DateTime)
    view_count = db.Column(db.Integer, default=0)
    like_count = db.Column(db.Integer, default=0)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    child = db.relationship('Child', backref='achievements')
    teacher = db.relationship('Teacher', backref='submitted_achievements')
    duplicate_of = db.relationship('Achievement', remote_side=[id], backref='duplicates')
    
    def generate_content_hash(self):
        content = f"{self.title}|{self.description or ''}|{self.keywords or ''}|{self.type.value}"
        return hashlib.sha256(content.encode('utf-8')).hexdigest()
    
    def calculate_similarity(self, other):
        if not other:
            return 0.0
        
        score = 0.0
        max_score = 0.0
        
        if self.title and other.title:
            max_score += 30
            title_sim = self._calculate_string_similarity(self.title, other.title)
            score += title_sim * 30
        
        if self.description and other.description:
            max_score += 25
            desc_sim = self._calculate_string_similarity(self.description, other.description)
            score += desc_sim * 25
        
        if self.type == other.type:
            max_score += 15
            score += 15
        
        if self.keywords and other.keywords:
            max_score += 20
            keyword_sim = self._calculate_keyword_similarity(self.keywords, other.keywords)
            score += keyword_sim * 20
        
        if self.achievement_date and other.achievement_date:
            max_score += 10
            days_diff = abs((self.achievement_date - other.achievement_date).days)
            if days_diff <= 7:
                score += 10
            elif days_diff <= 30:
                score += 5
        
        return score / max_score if max_score > 0 else 0.0
    
    def _calculate_string_similarity(self, str1, str2):
        if not str1 or not str2:
            return 0.0
        
        str1_lower = str1.lower()
        str2_lower = str2.lower()
        
        if str1_lower == str2_lower:
            return 1.0
        
        words1 = set(str1_lower.split())
        words2 = set(str2_lower.split())
        
        if not words1 or not words2:
            return 0.0
        
        intersection = words1 & words2
        union = words1 | words2
        
        return len(intersection) / len(union)
    
    def _calculate_keyword_similarity(self, keywords1, keywords2):
        if not keywords1 or not keywords2:
            return 0.0
        
        kws1 = set(kw.strip().lower() for kw in keywords1.split(','))
        kws2 = set(kw.strip().lower() for kw in keywords2.split(','))
        
        if not kws1 or not kws2:
            return 0.0
        
        intersection = kws1 & kws2
        union = kws1 | kws2
        
        return len(intersection) / len(union)
    
    def check_duplicate(self, threshold_high=0.8, threshold_medium=0.5):
        self.content_hash = self.generate_content_hash()
        
        potential_duplicates = Achievement.query.filter(
            Achievement.child_id == self.child_id,
            Achievement.id != self.id,
            Achievement.status != AchievementStatus.REJECTED
        ).all()
        
        highest_similarity = 0.0
        most_similar = None
        
        for ach in potential_duplicates:
            similarity = self.calculate_similarity(ach)
            if similarity > highest_similarity:
                highest_similarity = similarity
                most_similar = ach
        
        if highest_similarity >= threshold_high:
            self.duplicate_check_status = DuplicateCheckResult.HIGHLY_LIKELY_DUPLICATE
            self.duplicate_check_message = f"高度疑似重复，与成果ID {most_similar.id} 相似度 {highest_similarity:.2%}"
            self.duplicate_of_id = most_similar.id
        elif highest_similarity >= threshold_medium:
            self.duplicate_check_status = DuplicateCheckResult.POSSIBLE_DUPLICATE
            self.duplicate_check_message = f"可能重复，与成果ID {most_similar.id} 相似度 {highest_similarity:.2%}"
            self.duplicate_of_id = most_similar.id
        else:
            self.duplicate_check_status = DuplicateCheckResult.NO_DUPLICATE
            self.duplicate_check_message = "未检测到重复"
        
        return {
            'status': self.duplicate_check_status.value,
            'similarity': highest_similarity,
            'message': self.duplicate_check_message,
            'duplicate_of_id': self.duplicate_of_id
        }
    
    def to_dict(self):
        return {
            'id': self.id,
            'achievement_no': self.achievement_no,
            'child_id': self.child_id,
            'child_name': self.child.name if self.child else None,
            'teacher_id': self.teacher_id,
            'teacher_name': self.teacher.user.name if self.teacher and self.teacher.user else None,
            'type': self.type.value,
            'title': self.title,
            'description': self.description,
            'keywords': self.keywords,
            'achievement_date': self.achievement_date.isoformat() if self.achievement_date else None,
            'location': self.location,
            'status': self.status.value,
            'duplicate_check_status': self.duplicate_check_status.value,
            'duplicate_check_message': self.duplicate_check_message,
            'duplicate_of_id': self.duplicate_of_id,
            'submit_time': self.submit_time.isoformat() if self.submit_time else None,
            'review_time': self.review_time.isoformat() if self.review_time else None,
            'reviewed_by': self.reviewed_by,
            'review_comment': self.review_comment,
            'is_claimed': self.is_claimed,
            'claimed_by': self.claimed_by,
            'claimed_time': self.claimed_time.isoformat() if self.claimed_time else None,
            'view_count': self.view_count,
            'like_count': self.like_count,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class AchievementAttachment(db.Model):
    __tablename__ = 'achievement_attachments'
    
    id = db.Column(db.Integer, primary_key=True)
    achievement_id = db.Column(db.Integer, db.ForeignKey('achievements.id'), nullable=False)
    file_name = db.Column(db.String(200), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    file_type = db.Column(db.String(50))
    file_size = db.Column(db.Integer)
    is_primary = db.Column(db.Boolean, default=False)
    sort_order = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    achievement = db.relationship('Achievement', backref='attachments')
    
    def to_dict(self):
        return {
            'id': self.id,
            'achievement_id': self.achievement_id,
            'file_name': self.file_name,
            'file_path': self.file_path,
            'file_type': self.file_type,
            'file_size': self.file_size,
            'is_primary': self.is_primary,
            'sort_order': self.sort_order
        }


class AchievementReview(db.Model):
    __tablename__ = 'achievement_reviews'
    
    id = db.Column(db.Integer, primary_key=True)
    achievement_id = db.Column(db.Integer, db.ForeignKey('achievements.id'), nullable=False)
    reviewer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    review_status = db.Column(db.Enum(ReviewStatus), default=ReviewStatus.PENDING)
    comment = db.Column(db.Text)
    review_time = db.Column(db.DateTime, default=datetime.utcnow)
    is_final = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    achievement = db.relationship('Achievement', backref='reviews')
    reviewer = db.relationship('User', backref='achievement_reviews')
    
    def to_dict(self):
        return {
            'id': self.id,
            'achievement_id': self.achievement_id,
            'reviewer_id': self.reviewer_id,
            'reviewer_name': self.reviewer.name if self.reviewer else None,
            'review_status': self.review_status.value,
            'comment': self.comment,
            'review_time': self.review_time.isoformat() if self.review_time else None,
            'is_final': self.is_final
        }
