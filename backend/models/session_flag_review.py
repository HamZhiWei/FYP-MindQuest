import uuid
from datetime import datetime, timezone
from extensions import db


def _now():
    return datetime.now(timezone.utc)


class SessionFlagReview(db.Model):
    __tablename__ = 'session_flag_reviews'

    id                   = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id           = db.Column(db.String(36), db.ForeignKey('game_sessions.id'), nullable=False, index=True)
    original_flag_reason = db.Column(db.String(200))
    flagged_at           = db.Column(db.DateTime(timezone=True), nullable=False, default=_now)
    decision             = db.Column(db.String(10))   # null = pending, 'keep' | 'exclude'
    reviewed_at          = db.Column(db.DateTime(timezone=True))
    reviewed_by          = db.Column(db.String(100))

    session = db.relationship('GameSession', backref=db.backref('flag_reviews', lazy=True))
