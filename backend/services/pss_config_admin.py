"""Seed and read the ten PSS-10 questions shown to staff."""

from sqlalchemy.orm.attributes import flag_modified

from data.pss_indicator_config import PSS_QUESTION_DEFAULTS
from extensions import db
from models.pss_question_map import PssQuestionMap


def seed_pss_question_maps() -> None:
    rows = {
        row.question_id: row
        for row in db.session.execute(db.select(PssQuestionMap)).scalars()
    }
    changed = False
    for question_id, label, reverse, prompt in PSS_QUESTION_DEFAULTS:
        row = rows.get(question_id)
        if row is None:
            db.session.add(PssQuestionMap(
                question_id=question_id,
                label=label,
                prompt=prompt,
                reverse_scored=reverse,
                indicators=[],
            ))
            changed = True
            continue
        if not row.prompt:
            row.label = label
            changed = True
        if row.prompt != prompt:
            row.prompt = prompt
            changed = True
        if row.indicators:
            row.indicators = []
            flag_modified(row, 'indicators')
            changed = True
    if changed:
        db.session.commit()
        print('[seed] Updated PSS question text.')


def pss_config_payload() -> dict:
    rows = db.session.execute(
        db.select(PssQuestionMap).order_by(PssQuestionMap.question_id)
    ).scalars().all()
    return {'questions': [row.to_dict() for row in rows]}
