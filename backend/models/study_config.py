from datetime import datetime, timezone
from extensions import db


def _now():
    return datetime.now(timezone.utc)


class StudyConfig(db.Model):
    __tablename__ = 'study_config'

    # Single-row singleton — always id = 1
    id              = db.Column(db.Integer, primary_key=True)
    # List of up to 14 ISO date strings — Monday start of each teaching week (W1–W14).
    # Index 0 = Week 1, index 13 = Week 14. Each week runs 7 days from that date.
    semester_weeks  = db.Column(db.JSON, nullable=True)
    # Mid-sem break (1 week) sits between teaching blocks, e.g. after W7 before W8.
    midsem_start    = db.Column(db.String(10), nullable=True)
    # Finals (2 weeks) begin after W14 ends.
    finals_start    = db.Column(db.String(10), nullable=True)
    updated_at      = db.Column(db.DateTime(timezone=True), default=_now, onupdate=_now)

    @staticmethod
    def get() -> 'StudyConfig':
        cfg = db.session.get(StudyConfig, 1)
        if cfg is None:
            cfg = StudyConfig(id=1, semester_weeks=None)
            db.session.add(cfg)
            db.session.commit()
        return cfg
