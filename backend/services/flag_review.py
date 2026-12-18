from datetime import datetime, timezone

from extensions import db
from models import AuditLog, GameSession, SessionFlagReview
from utils.audit import write_audit


def _now():
    return datetime.now(timezone.utc)


def pending_review(session_id: str) -> SessionFlagReview | None:
    return db.session.execute(
        db.select(SessionFlagReview)
        .where(SessionFlagReview.session_id == session_id)
        .where(SessionFlagReview.decision.is_(None))
        .order_by(SessionFlagReview.flagged_at.desc())
    ).scalars().first()


def create_flag_review(session_id: str, reason: str, flagged_at=None) -> SessionFlagReview:
    existing = pending_review(session_id)
    if existing:
        if reason and not existing.original_flag_reason:
            existing.original_flag_reason = reason
        return existing

    review = SessionFlagReview(
        session_id=session_id,
        original_flag_reason=reason,
        flagged_at=flagged_at or _now(),
    )
    db.session.add(review)
    return review


def apply_flag_review(session: GameSession, decision: str, reviewed_by: str) -> SessionFlagReview:
    review = pending_review(session.id)
    if not review:
        review = SessionFlagReview(
            session_id=session.id,
            original_flag_reason=session.flag_reason,
            flagged_at=session.created_at or _now(),
        )
        db.session.add(review)

    original_reason = review.original_flag_reason or session.flag_reason
    review.decision     = decision
    review.reviewed_at  = _now()
    review.reviewed_by  = reviewed_by

    if decision == 'exclude':
        session.flagged_as_invalid = True
        suffix = ' [excluded by admin]'
        session.flag_reason = (
            (original_reason or '') + suffix
            if not (session.flag_reason or '').endswith(suffix)
            else session.flag_reason
        )
    else:
        session.flagged_as_invalid = False
        session.flag_reason = None

    write_audit(
        'FLAG_REVIEWED',
        entity_type='game_sessions',
        entity_id=session.id,
        performed_by=reviewed_by,
        details={'decision': decision, 'originalFlagReason': original_reason},
    )
    return review


def session_flag_dict(gs: GameSession, review: SessionFlagReview | None = None) -> dict:
    events = gs.decision_events
    avg_rt = round(sum(e.reaction_time_ms for e in events) / len(events)) if events else None
    risk_levels = [e.risk_level for e in events if e.risk_level]
    all_low = (
        gs.wellbeing_score is not None
        and gs.wellbeing_score.risk_band == 'LOW'
        and all(r.upper() == 'LOW' for r in risk_levels)
    )

    flag_reason = review.original_flag_reason if review else gs.flag_reason
    flagged_at  = review.flagged_at if review else gs.created_at

    item = {
        'sessionId':  gs.id,
        'scenarioId': gs.scenario_id,
        'flagReason': flag_reason,
        'avgRtMs':    avg_rt,
        'allLowRisk': all_low,
        'flaggedAt':  flagged_at.isoformat() if flagged_at else None,
        'reviewed':   review is not None and review.decision is not None,
    }
    if review and review.decision:
        item['reviewDecision'] = review.decision
        item['reviewedAt']     = review.reviewed_at.isoformat() if review.reviewed_at else None
        item['reviewedBy']     = review.reviewed_by
    return item


def _has_review_row(session_id: str) -> bool:
    return db.session.execute(
        db.select(SessionFlagReview.id).where(SessionFlagReview.session_id == session_id)
    ).first() is not None


def backfill_flag_reviews():
    """Migrate legacy audit-log reviews and flagged sessions into session_flag_reviews."""
    created = 0

    audit_logs = db.session.execute(
        db.select(AuditLog)
        .where(AuditLog.action == 'FLAG_REVIEWED')
        .order_by(AuditLog.performed_at.desc())
    ).scalars().all()
    seen: set[str] = set()
    for log in audit_logs:
        sid = log.entity_id
        if not sid or sid in seen:
            continue
        seen.add(sid)

        if _has_review_row(sid):
            continue

        details = log.details or {}
        gs = db.session.get(GameSession, sid)
        db.session.add(SessionFlagReview(
            session_id=sid,
            original_flag_reason=details.get('originalFlagReason') or (gs.flag_reason if gs else None),
            flagged_at=(gs.created_at if gs else None) or log.performed_at or _now(),
            decision=details.get('decision'),
            reviewed_at=log.performed_at,
            reviewed_by=log.performed_by,
        ))
        created += 1

    flagged_sessions = db.session.execute(
        db.select(GameSession).where(GameSession.flagged_as_invalid.is_(True))
    ).scalars().all()
    for gs in flagged_sessions:
        if pending_review(gs.id) or _has_review_row(gs.id):
            continue
        db.session.add(SessionFlagReview(
            session_id=gs.id,
            original_flag_reason=gs.flag_reason,
            flagged_at=gs.created_at or _now(),
        ))
        created += 1

    if created:
        db.session.commit()
        print(f'[migrate] Backfilled {created} session_flag_reviews row(s).')
