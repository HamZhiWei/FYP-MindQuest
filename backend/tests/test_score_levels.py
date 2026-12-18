import os
import tempfile

from app import create_app
from config import Config
from extensions import db
from models.decision_event import DecisionEvent
from models.game_session import GameSession
from models.wellbeing_score import WellbeingScore
from services.storyline_analytics import PeriodFilter, _duration_label, sleep_duration
from services.wellbeing_scorer import WellbeingScorer, _hours_asleep, _hours_score


def test_hours_slept_uses_the_seven_to_nine_band():
    assert _hours_asleep(22, 0, 7, 0) == 9
    assert _hours_asleep(2, 0, 7, 0) == 5
    assert _hours_score(7) == 0
    assert _hours_score(9) == 0
    assert _hours_score(6) == 1
    assert _hours_score(6.5) == 1
    assert _hours_score(9.5) == 1
    assert _hours_score(11) == 1
    assert _hours_score(5.9) == 2
    assert _hours_score(11.1) == 2


def _zero_score(session_id):
    return WellbeingScore(
        session_id=session_id,
        avoidance_score=0,
        sleep_sacrifice_score=0,
        anxiety_proxy_score=0,
        social_withdrawal_score=0,
        irritability_score=0,
        catastrophising_score=0,
        resilience_failure_score=0,
        dropout_penalty=0,
        composite_index=1,
        risk_band='LOW',
    )


def test_sleep_duration_counts_a_scored_play():
    assert _duration_label(_hours_asleep(22, 0, 7, 0)) == '9 h'
    assert _duration_label(_hours_asleep(2, 0, 7, 0)) == '5 h'
    assert _duration_label(3.5) == 'Under 4'
    assert _duration_label(12) == '12 h'
    assert _duration_label(12.1) == 'Over 12'

    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    app = None

    class C(Config):
        SQLALCHEMY_DATABASE_URI = 'sqlite:///' + path.replace('\\', '/')

    try:
        app = create_app(C)
        with app.app_context():
            kept = GameSession(
                scenario_id='sleep-decisions', anon_session_token='kept',
                completed=True, flagged_as_invalid=False,
            )
            fast = GameSession(
                scenario_id='sleep-decisions', anon_session_token='fast',
                completed=True, flagged_as_invalid=True,
            )
            db.session.add_all([kept, fast])
            db.session.flush()
            db.session.add_all([_zero_score(kept.id), _zero_score(fast.id)])
            db.session.add_all([
                DecisionEvent(
                    session_id=kept.id, node_id='bedtime', choice_key='BED_22:00',
                    reaction_time_ms=1000,
                ),
                DecisionEvent(
                    session_id=kept.id, node_id='wake', choice_key='WAKE_07:00',
                    reaction_time_ms=1000,
                ),
                DecisionEvent(
                    session_id=fast.id, node_id='bedtime', choice_key='BED_02:00',
                    reaction_time_ms=1000,
                ),
                DecisionEvent(
                    session_id=fast.id, node_id='wake', choice_key='WAKE_07:00',
                    reaction_time_ms=1000,
                ),
            ])
            db.session.commit()
            counts = {row['label']: row['count'] for row in sleep_duration(PeriodFilter())}
            assert counts['9 h'] == 1
            assert counts['5 h'] == 0
    finally:
        if app is not None:
            with app.app_context():
                db.engine.dispose()
        os.remove(path)


def test_one_play_reaches_the_new_ceilings():
    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    app = None

    class C(Config):
        SQLALCHEMY_DATABASE_URI = 'sqlite:///' + path.replace('\\', '/')

    sleep_choices = [
        {'nodeId': 'bedtime', 'choiceKey': 'BED_02:00', 'reactionTimeMs': 3000},
        {'nodeId': 'wake', 'choiceKey': 'WAKE_07:00', 'reactionTimeMs': 3000},
        {'nodeId': 'd1', 'choiceKey': 'START_NIGHT', 'reactionTimeMs': 3000},
        {'nodeId': 'd2c', 'choiceKey': 'ALL_NIGHTER', 'reactionTimeMs': 3000},
        {'nodeId': 'd3_awake_up', 'choiceKey': 'LIE_NO_SCREEN', 'reactionTimeMs': 3000},
        {'nodeId': 'd4_late', 'choiceKey': 'ASK_FRIEND_SIGN_IN', 'reactionTimeMs': 3000},
    ]
    assignment_choices = [
        {'nodeId': 'd1', 'choiceKey': 'LAST_MINUTE', 'reactionTimeMs': 3000},
        {'nodeId': 'd1c', 'choiceKey': 'ASK_FRIEND', 'reactionTimeMs': 3000},
        {'nodeId': 'd3', 'choiceKey': 'SCROLL_FIRST', 'reactionTimeMs': 3000},
        {'nodeId': 'd3a', 'choiceKey': 'AI_RUSH', 'reactionTimeMs': 3000},
    ]
    try:
        app = create_app(C)
        with app.app_context():
            sleep = GameSession(
                scenario_id='sleep-decisions', anon_session_token='t', completed=True,
            )
            scored = WellbeingScorer.score(sleep, sleep_choices).scenario_indicators
            assert scored['sleep_quality'] == 10
            assert scored['routine'] == 6.67
            assert scored['recovery'] == 10

            assignment = GameSession(
                scenario_id='assignment-deadline', anon_session_token='t', completed=True,
            )
            finished = WellbeingScorer.score(assignment, assignment_choices)
            scored = finished.scenario_indicators
            assert scored['avoidance'] == 10
            assert scored['sleep_sacrifice'] == 6.67
            assert scored['social_withdrawal'] == 5
            assert 'anxiety_rt' not in scored
            assert 'dropout' not in scored

            slow = [{**choice, 'reactionTimeMs': 20000} for choice in assignment_choices]
            assignment.completed = False
            left = WellbeingScorer.score(assignment, slow)
            assert left.scenario_indicators == scored
            assert left.composite_index == finished.composite_index
    finally:
        if app is not None:
            with app.app_context():
                db.engine.dispose()
        os.remove(path)
