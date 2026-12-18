import traceback
import uuid
from datetime import datetime, timezone
from flask import Blueprint, request, jsonify
from extensions import db
from models import GameSession, DecisionEvent, WellbeingScore
from models.semester import EDUCATION_CATEGORIES as _SEMESTER_CATEGORIES
from services.wellbeing_scorer import WellbeingScorer
from services.gaming_detector import GamingDetector
from services.session_validation import validate_choices
from services.playthrough import (
    ORDER_BY_SCENARIO, finalize_playthrough_composite, next_scenario_id,
    build_playthrough_summary, sessions_for_playthrough,
)
from data.choice_registry_v2 import CONTENT_VERSION, REGISTRY_VERSION
from utils.semester import resolve_from_semester, period_fields, time_of_day_bucket

sessions_bp = Blueprint('sessions', __name__)


def player_forbidden(session):
    """401 or 403 when the caller does not hold this play's secret, else None."""
    data = request.get_json(silent=True) or {}
    token = (
        request.headers.get('X-Session-ID')
        or request.args.get('anonSessionToken')
        or data.get('anonSessionToken')
    )
    if not token:
        return jsonify({'error': 'Missing anonymous session token'}), 401
    if token != session.anon_session_token:
        return jsonify({'error': 'Forbidden'}), 403
    return None


def _resolve_period(started_at, education_category: str | None = None):
    """Tag the play onto the current semester for the player's education category."""
    from models.semester import Semester
    semester = Semester.current(education_category)
    if semester is None:
        return None, None
    return resolve_from_semester(started_at, semester), semester.id


_YEAR_MAP = {'Year 1': 1, 'Year 2': 2, 'Year 3': 3, 'Year 4': 4}
_EDUCATION_CATEGORIES = set(_SEMESTER_CATEGORIES)


def _now():
    return datetime.now(timezone.utc)


def _parse_year(value) -> int | None:
    """Accept 'Year 1'/'Year 2'/… strings or plain integers."""
    if value is None or value == '':
        return None
    if isinstance(value, int):
        return value if value in _YEAR_MAP.values() else None
    return _YEAR_MAP.get(str(value))


def _education_category(value) -> str | None:
    text = str(value or '').strip()
    return text if text in _EDUCATION_CATEGORIES else None


def _profile_year(category: str | None, value) -> int | None:
    if category != 'Undergraduate':
        return None
    return _parse_year(value)


@sessions_bp.route('/playthroughs/start', methods=['POST'])
def start_playthrough():
    """Begin a full 3-scenario journey; returns a shared playthrough_id."""
    try:
        data = request.get_json(silent=True) or {}
        sent = data.get('anonSessionToken')
        init_id = data.get('sessionId') or request.headers.get('X-Session-ID')
        init_session = db.session.get(GameSession, init_id) if init_id else None
        if init_session is not None and sent and sent == init_session.anon_session_token:
            anon_token = sent
        elif sent and init_session is None:
            anon_token = sent
        else:
            anon_token = str(uuid.uuid4())
        playthrough_id = str(uuid.uuid4())
        return jsonify({
            'playthroughId': playthrough_id,
            'anonSessionToken': anon_token,
            'firstScenarioId': 'assignment-deadline',
            'playthroughOrder': 1,
        }), 201
    except Exception:
        traceback.print_exc()
        return jsonify({'error': 'Internal server error'}), 500


@sessions_bp.route('/sessions/init', methods=['POST'])
def init_session():
    try:
        data = request.get_json(silent=True) or {}
        profile = data.get('profileData', {})
        anon_token = data.get('anonSessionToken') or str(uuid.uuid4())
        category = _education_category(profile.get('educationCategory'))

        session = GameSession(
            scenario_id=data.get('scenarioId') or 'unknown',
            anon_session_token=anon_token,
            started_at=_now(),
            gender=profile.get('gender'),
            faculty=profile.get('faculty'),
            education_category=category,
            year_of_study=_profile_year(category, profile.get('yearOfStudy')),
        )
        db.session.add(session)
        db.session.commit()
        return jsonify({'sessionId': session.id, 'anonSessionToken': anon_token}), 201

    except Exception:
        traceback.print_exc()
        return jsonify({'error': 'Internal server error'}), 500


@sessions_bp.route('/sessions', methods=['POST'])
def submit_session():
    try:
        data = request.get_json(silent=True)
        if not data:
            return jsonify({'error': 'Request body is required'}), 400

        for field in ('scenarioId', 'choices', 'startedAt', 'completedAt'):
            if field not in data:
                return jsonify({'error': f'{field} is required'}), 400

        if not isinstance(data['choices'], list):
            return jsonify({'error': 'choices must be an array', 'code': 'INVALID_CHOICES'}), 400

        validation_error = validate_choices(data['scenarioId'], data['choices'])
        if validation_error:
            return jsonify({'error': validation_error, 'code': 'INVALID_SCENARIO_PAYLOAD'}), 400

        try:
            started_at = datetime.fromisoformat(data['startedAt'].replace('Z', '+00:00'))
            ended_at   = datetime.fromisoformat(data['completedAt'].replace('Z', '+00:00'))
        except (ValueError, AttributeError):
            return jsonify({'error': 'startedAt and completedAt must be ISO 8601 strings'}), 400

        choices = data['choices']
        anon_token = (
            data.get('anonSessionToken')
            or request.headers.get('X-Session-ID')
            or str(uuid.uuid4())
        )

        # Look up the init session (profile holder) to copy demographics
        init_id = data.get('sessionId')
        init_session = db.session.get(GameSession, init_id) if init_id else None

        playthrough_id = (data.get('playthroughId') or '').strip() or None
        play_mode = 'full' if playthrough_id else 'single'
        playthrough_order = None
        if playthrough_id:
            order = data.get('playthroughOrder')
            expected = ORDER_BY_SCENARIO.get(data['scenarioId'])
            if order is None or int(order) != expected:
                return jsonify({
                    'error': f'playthroughOrder must be {expected} for {data["scenarioId"]}',
                    'code': 'INVALID_PLAYTHROUGH_ORDER',
                }), 400
            playthrough_order = int(order)

        content_version = data.get('contentVersion') or CONTENT_VERSION
        registry_version = data.get('registryVersion') or REGISTRY_VERSION
        education_category = init_session.education_category if init_session else None
        resolved_period, semester_id = _resolve_period(_now(), education_category)
        period = period_fields(resolved_period)

        owner = None
        if playthrough_id:
            owner = db.session.execute(
                db.select(GameSession)
                .where(GameSession.playthrough_id == playthrough_id)
                .order_by(GameSession.created_at)
            ).scalars().first()
        if owner is None:
            owner = init_session
        if owner is not None:
            denied = player_forbidden(owner)
            if denied:
                return denied
            anon_token = owner.anon_session_token

        # shortcut: a retry returns the first saved score; unique (playthrough_id, scenario_id) if two requests can insert together
        replay = None
        if playthrough_id:
            replay = db.session.execute(
                db.select(GameSession)
                .join(WellbeingScore, WellbeingScore.session_id == GameSession.id)
                .where(GameSession.playthrough_id == playthrough_id)
                .where(GameSession.scenario_id == data['scenarioId'])
                .order_by(GameSession.created_at)
            ).scalars().first()
            if replay is not None:
                denied = player_forbidden(replay)
                if denied:
                    return denied

        playthrough_composite = None
        next_scenario = None
        journey_complete = False
        if replay is None:
            session = GameSession(
                scenario_id=data['scenarioId'],
                playthrough_id=playthrough_id,
                playthrough_order=playthrough_order,
                play_mode=play_mode,
                anon_session_token=anon_token,
                started_at=started_at,
                ended_at=ended_at,
                completed=data.get('completed', True),
                total_decisions_made=len(choices),
                content_version=content_version,
                registry_version=registry_version,
                study_period=period['study_period'],
                semester_week=period['semester_week'],
                semester_id=semester_id,
                time_of_day_bucket=time_of_day_bucket(started_at),
                gender=init_session.gender if init_session else None,
                age_group=init_session.age_group if init_session else None,
                faculty=init_session.faculty if init_session else None,
                education_category=education_category,
                year_of_study=init_session.year_of_study if init_session else None,
            )
            db.session.add(session)
            db.session.flush()

            for index, choice in enumerate(choices):
                event = DecisionEvent(
                    session_id=session.id,
                    node_id=choice['nodeId'],
                    choice_key=choice['choiceKey'],
                    reaction_time_ms=int(choice.get('reactionTimeMs', 0)),
                    risk_level=choice.get('riskLevel') or None,
                    sequence_index=index,
                )
                db.session.add(event)

            wellbeing = WellbeingScorer.score(session, choices)
            db.session.add(wellbeing)

            flagged, reason = GamingDetector.check(choices)
            if flagged:
                from services.flag_review import create_flag_review
                session.flagged_as_invalid = True
                session.flag_reason = reason
                create_flag_review(session.id, reason)

            if playthrough_id and playthrough_order == 3:
                playthrough_composite = finalize_playthrough_composite(playthrough_id)
                journey_complete = True
            elif playthrough_id and playthrough_order:
                next_scenario = next_scenario_id(playthrough_order)
            db.session.commit()
        else:
            session = replay
            wellbeing = replay.wellbeing_score
            content_version = session.content_version or content_version
            registry_version = session.registry_version or registry_version
            if playthrough_order == 3:
                playthrough_composite = wellbeing.playthrough_composite
                journey_complete = True
            elif playthrough_order:
                next_scenario = next_scenario_id(playthrough_order)

        return jsonify({
            'sessionId': session.id,
            'compositeIndex': wellbeing.composite_index,
            'riskBand': wellbeing.risk_band,
            'scenarioIndicators': wellbeing.scenario_indicators,
            'contentVersion': content_version,
            'registryVersion': registry_version,
            'weightVersion': wellbeing.weight_version,
            'playthroughId': playthrough_id,
            'playthroughOrder': playthrough_order,
            'playthroughComposite': playthrough_composite,
            'nextScenarioId': next_scenario,
            'journeyComplete': journey_complete,
        }), 201

    except Exception:
        traceback.print_exc()
        return jsonify({'error': 'Internal server error'}), 500


@sessions_bp.route('/playthroughs/<playthrough_id>/summary', methods=['GET'])
def playthrough_summary(playthrough_id):
    """Return scored journey data for the player summary screen (anon token required)."""
    try:
        sessions = sessions_for_playthrough(playthrough_id)
        if not sessions:
            return jsonify({'error': 'Playthrough not found'}), 404

        denied = player_forbidden(sessions[0])
        if denied:
            return denied

        summary = build_playthrough_summary(playthrough_id)
        if not summary or not summary['scenarios']:
            return jsonify({'error': 'Playthrough summary not ready yet'}), 404

        return jsonify(summary), 200

    except Exception:
        traceback.print_exc()
        return jsonify({'error': 'Internal server error'}), 500


@sessions_bp.route('/profile', methods=['POST'])
def submit_profile():
    try:
        data = request.get_json(silent=True) or {}
        session_id = data.get('sessionId') or request.headers.get('X-Session-ID')

        category = _education_category(data.get('educationCategory'))
        year = _profile_year(category, data.get('yearOfStudy'))

        if session_id:
            session = db.session.get(GameSession, session_id)
            if not session:
                return jsonify({'error': 'Session not found'}), 404
            denied = player_forbidden(session)
            if denied:
                return denied
            session.gender       = data.get('gender',    session.gender)
            session.faculty      = data.get('faculty',   session.faculty)
            if category is not None:
                session.education_category = category
                session.year_of_study = year
            elif year is not None:
                session.year_of_study = year
            db.session.commit()
            return jsonify({'ok': True, 'sessionId': session.id}), 200

        anon_token = data.get('anonSessionToken') or str(uuid.uuid4())
        session = GameSession(
            scenario_id='pending',
            anon_session_token=anon_token,
            started_at=_now(),
            gender=data.get('gender'),
            faculty=data.get('faculty'),
            education_category=category,
            year_of_study=year,
        )
        db.session.add(session)
        db.session.commit()
        return jsonify({'ok': True, 'sessionId': session.id}), 201

    except Exception:
        traceback.print_exc()
        return jsonify({'error': 'Internal server error'}), 500


@sessions_bp.route('/sessions/<session_id>/flag-review', methods=['PATCH'])
def flag_review(session_id):
    try:
        from routes.auth import require_admin
        from services.flag_review import apply_flag_review
        from flask import g

        @require_admin
        def _inner():
            data     = request.get_json(silent=True) or {}
            decision = data.get('decision')
            if decision not in ('keep', 'exclude'):
                return jsonify({'error': 'decision must be "keep" or "exclude"'}), 400
            session = db.get_or_404(GameSession, session_id)
            apply_flag_review(session, decision, g.current_user)
            db.session.commit()
            return jsonify({'ok': True, 'decision': decision})

        return _inner()
    except Exception:
        traceback.print_exc()
        return jsonify({'error': 'Internal server error'}), 500
