from datetime import date
from flask import Blueprint, request, jsonify, g
from routes.auth import require_admin
from extensions import db
from models.study_config import StudyConfig
from models.game_session import GameSession
from utils.audit import write_audit
from utils.semester import resolve_session_period, period_fields

config_bp = Blueprint('config', __name__)


def _validate_weeks(raw: list) -> tuple[list[str | None], str | None]:
    """Validate and normalise a list of ISO date strings. Returns (cleaned, error)."""
    if not isinstance(raw, list):
        return [], 'semesterWeeks must be an array'
    if len(raw) > 14:
        return [], 'semesterWeeks must have at most 14 entries'
    cleaned = []
    for i, item in enumerate(raw):
        if item is None or item == '':
            cleaned.append(None)
            continue
        try:
            cleaned.append(date.fromisoformat(item).isoformat())
        except (ValueError, TypeError):
            return [], f'semesterWeeks[{i}] is not a valid ISO date (YYYY-MM-DD)'
    return cleaned, None


def _validate_date_field(value, field_name: str) -> tuple[str | None, str | None]:
    if value is None or value == '':
        return None, None
    try:
        return date.fromisoformat(value).isoformat(), None
    except (ValueError, TypeError):
        return None, f'{field_name} is not a valid ISO date (YYYY-MM-DD)'


def _config_payload(cfg: StudyConfig) -> dict:
    return {
        'semesterWeeks': cfg.semester_weeks or [],
        'midsemStart':   cfg.midsem_start,
        'finalsStart':   cfg.finals_start,
        'updatedAt':     cfg.updated_at.isoformat() if cfg.updated_at else None,
    }


def _apply_period(session, cfg: StudyConfig) -> bool:
    if not session.started_at:
        return False
    resolved = resolve_session_period(
        session.started_at,
        cfg.semester_weeks,
        cfg.midsem_start,
        cfg.finals_start,
    )
    if not resolved:
        return False
    fields = period_fields(resolved)
    session.study_period = fields['study_period']
    session.semester_week = fields['semester_week']
    if session.pss10_response:
        session.pss10_response.semester_week = session.semester_week
    return True


@config_bp.route('/config', methods=['GET'])
@require_admin
def get_config():
    cfg = StudyConfig.get()
    return jsonify(_config_payload(cfg))


@config_bp.route('/config', methods=['PATCH'])
@require_admin
def update_config():
    data = request.get_json(silent=True) or {}

    cleaned, error = _validate_weeks(data.get('semesterWeeks', []))
    if error:
        return jsonify({'error': error}), 400

    midsem, error = _validate_date_field(data.get('midsemStart'), 'midsemStart')
    if error:
        return jsonify({'error': error}), 400

    finals, error = _validate_date_field(data.get('finalsStart'), 'finalsStart')
    if error:
        return jsonify({'error': error}), 400

    cfg = StudyConfig.get()
    cfg.semester_weeks = cleaned or None
    cfg.midsem_start   = midsem
    cfg.finals_start   = finals
    write_audit(
        'CONFIG_UPDATED',
        entity_type='study_config',
        entity_id='1',
        performed_by=g.current_user,
        details=_config_payload(cfg),
    )
    db.session.commit()
    return jsonify(_config_payload(cfg))


@config_bp.route('/config/backfill', methods=['POST'])
@require_admin
def backfill_semester_weeks():
    """Retroactively tag sessions missing study_period / semester_week."""
    cfg = StudyConfig.get()
    if not cfg.semester_weeks and not cfg.midsem_start and not cfg.finals_start:
        return jsonify({'error': 'No study period configured'}), 400

    sessions = db.session.execute(db.select(GameSession)).scalars().all()

    updated = 0
    for session in sessions:
        if _apply_period(session, cfg):
            updated += 1

    db.session.commit()
    return jsonify({'updated': updated})
