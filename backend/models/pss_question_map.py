from extensions import db


class PssQuestionMap(db.Model):
    """One PSS-10 question shown to staff. indicators is unused; old rows are cleared on startup."""

    __tablename__ = 'pss_question_maps'

    question_id = db.Column(db.SmallInteger, primary_key=True)
    label = db.Column(db.String(160), nullable=False)
    prompt = db.Column(db.Text, nullable=True)
    reverse_scored = db.Column(db.Boolean, nullable=False, default=False)
    indicators = db.Column(db.JSON, nullable=False, default=list)

    def to_dict(self) -> dict:
        return {
            'id': self.question_id,
            'label': self.label,
            'prompt': self.prompt or self.label,
            'reverseScored': bool(self.reverse_scored),
        }
