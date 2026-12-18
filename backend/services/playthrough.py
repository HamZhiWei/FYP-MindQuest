"""Full-journey playthrough helpers — links 3 scenario sessions."""

from models.decision_event import DecisionEvent
from models.game_session import GameSession
from models.pss10_response import PSS10Response
from models.scoring_weight import ScoringWeight
from models.wellbeing_score import WellbeingScore
from extensions import db
from sqlalchemy import delete, update

PLAYTHROUGH_SCENARIOS: list[tuple[str, int]] = [
    ('assignment-deadline', 1),
    ('sleep-decisions', 2),
    ('social-interaction', 3),
]

SCENARIO_BY_ORDER = {order: sid for sid, order in PLAYTHROUGH_SCENARIOS}
ORDER_BY_SCENARIO = {sid: order for sid, order in PLAYTHROUGH_SCENARIOS}

SCENARIO_LABELS: dict[str, str] = {
    'assignment-deadline': 'Scenario 1 ● Assignment Deadline',
    'sleep-decisions': 'Scenario 2 ● Sleep Decisions',
    'social-interaction': 'Scenario 3 ● Social Interaction',
}

_SCENARIO_WEIGHT_ATTR = {
    'assignment-deadline': 'w_game_deadline',
    'sleep-decisions':     'w_game_sleep',
    'social-interaction':  'w_game_social',
}


def next_scenario_id(current_order: int) -> str | None:
    return SCENARIO_BY_ORDER.get(current_order + 1)


def drop_duplicate_scenario_saves() -> int:
    """Keep the earliest score when one journey stored the same story twice."""
    rows = list(db.session.execute(
        db.select(GameSession)
        .where(GameSession.playthrough_id.isnot(None))
        .order_by(GameSession.created_at, GameSession.id)
    ).scalars().all())
    kept: dict[tuple[str, str], GameSession] = {}
    removed = 0
    for session in rows:
        key = (session.playthrough_id, session.scenario_id)
        first = kept.get(key)
        if first is None:
            kept[key] = session
            continue
        form = session.pss10_response
        if form is not None and first.pss10_response is None:
            db.session.execute(
                update(PSS10Response)
                .where(PSS10Response.id == form.id)
                .values(session_id=first.id)
            )
        else:
            db.session.execute(
                delete(PSS10Response).where(PSS10Response.session_id == session.id)
            )
        db.session.execute(delete(DecisionEvent).where(DecisionEvent.session_id == session.id))
        db.session.execute(delete(WellbeingScore).where(WellbeingScore.session_id == session.id))
        db.session.execute(delete(GameSession).where(GameSession.id == session.id))
        db.session.expire_all()
        removed += 1
    if removed:
        db.session.commit()
        print(f'[migrate] Removed {removed} duplicate scenario saves.')
    return removed


def sessions_for_playthrough(playthrough_id: str) -> list[GameSession]:
    return db.session.execute(
        db.select(GameSession)
        .where(GameSession.playthrough_id == playthrough_id)
        .order_by(GameSession.playthrough_order)
    ).scalars().all()


def compute_playthrough_composite(playthrough_id: str) -> float | None:
    """Weighted cross-scenario composite using active scoring weights."""
    sessions = sessions_for_playthrough(playthrough_id)
    if len(sessions) < 3:
        return None

    weights = db.session.execute(
        db.select(ScoringWeight).filter_by(is_active=True)
    ).scalar_one_or_none()
    if not weights:
        return None

    composites: dict[str, float] = {}
    for session in sessions:
        ws = session.wellbeing_score
        if ws:
            composites[session.scenario_id] = ws.composite_index

    if len(composites) < 3:
        return None

    total = sum(
        composites.get(sid, 0.0) * getattr(weights, _SCENARIO_WEIGHT_ATTR[sid])
        for sid in ORDER_BY_SCENARIO
    )
    return round(min(10.0, max(0.0, total)), 2)


def finalize_playthrough_composite(playthrough_id: str) -> float | None:
    """Compute and store playthrough_composite on the scenario-3 wellbeing row."""
    value = compute_playthrough_composite(playthrough_id)
    if value is None:
        return None

    session = db.session.execute(
        db.select(GameSession)
        .where(GameSession.playthrough_id == playthrough_id)
        .where(GameSession.playthrough_order == 3)
    ).scalar_one_or_none()
    if session and session.wellbeing_score:
        session.wellbeing_score.playthrough_composite = value
    return value


def _node_sort_key(node_id: str) -> tuple:
    if node_id.startswith('D') and node_id[1:].isdigit():
        return (0, int(node_id[1:]))
    return (1, node_id)


def build_playthrough_summary(playthrough_id: str) -> dict | None:
    """Aggregate journey choices, scores, and indicators for the player summary UI."""
    sessions = sessions_for_playthrough(playthrough_id)
    if not sessions:
        return None

    scenarios: list[dict] = []
    playthrough_composite = None

    for session in sessions:
        ws = session.wellbeing_score
        if not ws:
            continue

        events = sorted(
            session.decision_events,
            key=lambda e: (_node_sort_key(e.node_id), e.occurred_at or e.id),
        )
        choices = [
            {
                'nodeId': e.node_id,
                'choiceKey': e.choice_key,
                'riskLevel': (e.risk_level or 'low').lower(),
                'reactionTimeMs': e.reaction_time_ms,
            }
            for e in events
        ]

        scenarios.append({
            'scenarioId': session.scenario_id,
            'scenarioLabel': SCENARIO_LABELS.get(session.scenario_id, session.scenario_id),
            'playthroughOrder': session.playthrough_order,
            'compositeIndex': ws.composite_index,
            'riskBand': ws.risk_band,
            'indicators': ws.scenario_indicators or {},
            'choices': choices,
        })

        if session.playthrough_order == 3 and ws.playthrough_composite is not None:
            playthrough_composite = ws.playthrough_composite

    if playthrough_composite is None and len(sessions) >= 3:
        playthrough_composite = compute_playthrough_composite(playthrough_id)

    return {
        'playthroughId': playthrough_id,
        'playthroughComposite': playthrough_composite,
        'scenarios': scenarios,
    }
