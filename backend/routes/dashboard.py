from flask import Blueprint, request, jsonify, g
from sqlalchemy import case, func

from routes.auth import require_admin
from extensions import db
from models import NON_STORY_IDS, GameSession, WellbeingScore, SessionFlagReview
from services.flag_review import apply_flag_review, session_flag_dict
from utils.semester import period_label

dashboard_bp = Blueprint('dashboard', __name__)

# (study_period, week) — week is 1–14 for teaching, 1–2 for finals, None for midsem
PeriodSlot = tuple[str, int | None]


def _game_filter(game: str):
    base = GameSession.scenario_id.notin_(NON_STORY_IDS)
    if game and game != 'all':
        return db.and_(base, GameSession.scenario_id == game)
    return base


def _parse_weeks_param(raw: str | None) -> list[int] | None:
    if not raw:
        return None
    weeks = []
    for part in raw.split(','):
        part = part.strip()
        if part.isdigit():
            n = int(part)
            if 1 <= n <= 14:
                weeks.append(n)
    return sorted(set(weeks)) or None


def _period_slots(period: str, selected_weeks: list[int] | None) -> list[PeriodSlot]:
    if selected_weeks:
        return [('teaching', w) for w in selected_weeks]
    if period == 'midsem':
        return [('midsem', None)]
    if period == 'finals':
        return [('finals', 1), ('finals', 2)]
    return [('teaching', w) for w in range(1, 15)]


def _period_filter(period: str, selected_weeks: list[int] | None):
    if selected_weeks:
        return db.and_(
            GameSession.study_period == 'teaching',
            GameSession.semester_week.in_(selected_weeks),
        )
    if period == 'midsem':
        return GameSession.study_period == 'midsem'
    if period == 'finals':
        return GameSession.study_period == 'finals'
    # Full semester: teaching weeks W1–W14, plus untagged sessions (no study
    # dates configured yet, or played outside configured ranges).
    return db.or_(
        db.and_(
            GameSession.study_period == 'teaching',
            GameSession.semester_week >= 1,
            GameSession.semester_week <= 14,
        ),
        GameSession.study_period.is_(None),
    )


def _parse_filters():
    game   = request.args.get('game', 'all')
    period = request.args.get('period', 'full')
    weeks  = _parse_weeks_param(request.args.get('weeks'))
    return game, period, weeks


def _representative_session_filter():
    """Singles, or scenario 3 for a full journey — one row per participant."""
    return db.or_(
        GameSession.playthrough_id.is_(None),
        GameSession.playthrough_order == 3,
    )


def _composite_value_expr(game: str):
    """All scenarios: playthrough_composite when set; else per-scenario composite."""
    if game and game != 'all':
        return WellbeingScore.composite_index
    return case(
        (
            db.and_(
                GameSession.playthrough_id.isnot(None),
                WellbeingScore.playthrough_composite.isnot(None),
            ),
            WellbeingScore.playthrough_composite,
        ),
        else_=WellbeingScore.composite_index,
    )


# Analytics

@dashboard_bp.route('/trend', methods=['GET'])
@require_admin
def trend():
    game, period, selected_weeks = _parse_filters()
    slots = _period_slots(period, selected_weeks)
    period_f = _period_filter(period, selected_weeks)

    trend_query = (
        db.select(
            GameSession.study_period,
            GameSession.semester_week,
            func.avg(_composite_value_expr(game)).label('avg_composite'),
            func.avg(WellbeingScore.sleep_sacrifice_score).label('avg_sleep'),
            func.count(GameSession.id).label('total'),
            func.sum(case((WellbeingScore.risk_band == 'HIGH', 1), else_=0)).label('high_risk'),
            func.sum(case((GameSession.completed.is_(False), 1), else_=0)).label('dropouts'),
        )
        .join(WellbeingScore, WellbeingScore.session_id == GameSession.id)
        .where(_game_filter(game))
        .where(period_f)
        .where(GameSession.flagged_as_invalid.is_not(True))
    )
    if not game or game == 'all':
        trend_query = trend_query.where(_representative_session_filter())

    rows = db.session.execute(
        trend_query
        .group_by(GameSession.study_period, GameSession.semester_week)
        .order_by(GameSession.study_period, GameSession.semester_week)
    ).all()

    by_slot = {(r.study_period, r.semester_week): r for r in rows}
    result = []
    for study_period, week in slots:
        row = by_slot.get((study_period, week))
        if row and row.total:
            total = int(row.total)
            result.append({
                'week':               week or 0,
                'weekLabel':          period_label(study_period, week),
                'avgComposite':       round(float(row.avg_composite or 0), 2),
                'sleepSacrificeRate': round(float(row.avg_sleep or 0), 2),
                'totalSessions':      total,
                'highRiskCount':      int(row.high_risk or 0),
                'dropoutRate':        round(int(row.dropouts or 0) / int(row.total) * 100, 1),
            })
        else:
            result.append({
                'week': week or 0, 'weekLabel': period_label(study_period, week),
                'avgComposite': None, 'sleepSacrificeRate': None,
                'totalSessions': 0, 'highRiskCount': 0, 'dropoutRate': None,
            })

    return jsonify(result)

# not used
@dashboard_bp.route('/metrics', methods=['GET'])
@require_admin
def metrics():
    game, period, selected_weeks = _parse_filters()

    row = db.session.execute(
        db.select(
            func.count(GameSession.id),
            func.avg(WellbeingScore.composite_index),
            func.sum(case((WellbeingScore.risk_band == 'HIGH', 1), else_=0)),
            func.avg(WellbeingScore.sleep_sacrifice_score),
        )
        .join(WellbeingScore, WellbeingScore.session_id == GameSession.id, isouter=True)
        .where(_game_filter(game))
        .where(_period_filter(period, selected_weeks))
        .where(GameSession.flagged_as_invalid.is_not(True))
    ).one()

    total = int(row[0] or 0)
    high  = int(row[2] or 0)
    return jsonify({
        'totalSessions':      total,
        'avgComposite':       round(float(row[1]), 2) if row[1] is not None else None,
        'highRiskPct':        round(high / total * 100, 1) if total else 0,
        'sleepSacrificePct':  round(float(row[3]), 2) if row[3] is not None else 0,
    })


# Flagged sessions

@dashboard_bp.route('/flagged', methods=['GET'])
@require_admin
def list_flagged():
    status = request.args.get('status', 'pending')
    if status not in ('pending', 'history'):
        return jsonify({'error': 'status must be "pending" or "history"'}), 400

    if status == 'pending':
        rows = db.session.execute(
            db.select(SessionFlagReview, GameSession)
            .join(GameSession, GameSession.id == SessionFlagReview.session_id)
            .where(SessionFlagReview.decision.is_(None))
            .where(_game_filter('all'))
            .order_by(SessionFlagReview.flagged_at.desc())
        ).all()
        result = [session_flag_dict(gs, review) for review, gs in rows]
    else:
        rows = db.session.execute(
            db.select(SessionFlagReview, GameSession)
            .join(GameSession, GameSession.id == SessionFlagReview.session_id)
            .where(SessionFlagReview.decision.is_not(None))
            .where(_game_filter('all'))
            .order_by(SessionFlagReview.reviewed_at.desc())
        ).all()
        result = [session_flag_dict(gs, review) for review, gs in rows]

    return jsonify(result)


@dashboard_bp.route('/flagged/<session_id>', methods=['PATCH'])
@require_admin
def review_flagged(session_id):
    data     = request.get_json(silent=True) or {}
    decision = data.get('decision')
    if decision not in ('keep', 'exclude'):
        return jsonify({'error': 'decision must be "keep" or "exclude"'}), 400

    session = db.get_or_404(GameSession, session_id)
    apply_flag_review(session, decision, g.current_user)
    db.session.commit()
    return jsonify({'success': True})


# Legacy / supporting routes (used by dashboard UI)

@dashboard_bp.route('/sessions', methods=['GET'])
@require_admin
def list_sessions():
    page         = request.args.get('page', 1, type=int)
    per_page     = request.args.get('per_page', 20, type=int)
    flagged_only = request.args.get('flagged', 'false').lower() == 'true'

    query = db.select(GameSession).where(_game_filter('all')).order_by(GameSession.created_at.desc())
    from services.storyline_analytics import period_filter_from_args
    period = period_filter_from_args(request.args)
    if period.semester_id:
        query = query.where(GameSession.semester_id == period.semester_id)
    if period.slots:
        query = query.where(db.or_(*[
            db.and_(GameSession.study_period == kind, GameSession.semester_week == week)
            for kind, week in period.slots
        ]))
    if period.education_category:
        query = query.where(GameSession.education_category == period.education_category)
    if period.faculty:
        query = query.where(GameSession.faculty == period.faculty)
    if flagged_only:
        query = query.where(GameSession.flagged_as_invalid.is_(True))

    sessions = db.paginate(query, page=page, per_page=per_page, error_out=False)
    return jsonify({
        'sessions': [{
            **s.to_dict(),
            'flagReason':  s.flag_reason,
            'submittedAt': s.created_at.isoformat() if s.created_at else None,
            'riskBand': s.wellbeing_score.risk_band if s.wellbeing_score else None,
            'compositeIndex': s.wellbeing_score.composite_index if s.wellbeing_score else None,
        } for s in sessions.items],
        'total': sessions.total,
        'page':  sessions.page,
        'pages': sessions.pages,
    })


@dashboard_bp.route('/sessions/<session_id>', methods=['GET'])
@require_admin
def get_session(session_id):
    session = db.get_or_404(GameSession, session_id)
    data = session.to_dict()
    data['decisions']      = [d.to_dict() for d in session.decision_events]
    data['pss10']          = session.pss10_response.to_dict() if session.pss10_response else None
    data['wellbeingScore'] = session.wellbeing_score.to_dict() if session.wellbeing_score else None
    data['flagReason']     = session.flag_reason
    return jsonify(data)
