import uuid
from datetime import datetime, timezone
from sqlalchemy import Index, text
from extensions import db


class WellbeingTip(db.Model):
    __tablename__ = 'wellbeing_tips'

    id          = db.Column(db.String(36), primary_key=True,
                    default=lambda: str(uuid.uuid4()))
    scenario_id = db.Column(db.String(50), nullable=False)
    tip_order      = db.Column(db.SmallInteger, nullable=False)
    tip_title      = db.Column(db.String(160))
    tip_text       = db.Column(db.Text, nullable=False)
    tip_actions    = db.Column(db.Text)          # one recommended action per line
    reference_name = db.Column(db.String(240))
    reference_url  = db.Column(db.Text)
    pss_items      = db.Column(db.String(50))    # unused; kept so old rows still load
    indicator      = db.Column(db.String(50))    # e.g. "avoidance"
    is_active   = db.Column(db.Boolean, default=True, nullable=False)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at  = db.Column(db.DateTime, default=datetime.utcnow,
                    onupdate=datetime.utcnow)

    __table_args__ = (
        Index(
            'uq_scenario_tip_order_active',
            'scenario_id',
            'tip_order',
            unique=True,
            postgresql_where=text('is_active IS TRUE'),
        ),
    )

    def to_dict(self):
        return {
            'id':         self.id,
            'scenarioId': self.scenario_id,
            'tipOrder':      self.tip_order,
            'tipTitle':      self.tip_title,
            'tipText':       self.tip_text,
            'tipActions':    self.tip_actions,
            'referenceName': self.reference_name,
            'referenceUrl':  self.reference_url,
            'pssItems':      self.pss_items,
            'indicator':  self.indicator,
            'isActive':   self.is_active,
            'createdAt':  self.created_at.isoformat(),
            'updatedAt':  self.updated_at.isoformat(),
        }
