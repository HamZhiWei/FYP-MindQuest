import os
import tempfile

from app import create_app
from config import Config
from extensions import db
from models import GameSession, PSS10Response, WellbeingScore
from services.spearman import spearman
from services.storyline_analytics import PeriodFilter, pss_comparison


def test_spearman_of_a_short_list():
    rho, p_value = spearman([10, 20, 30, 40, 50], [1, 3, 2, 5, 4])
    assert rho == 0.8
    assert p_value is not None and 0.09 < p_value < 0.12
    rho, p_value = spearman([1, 2, 3], [3, 2, 1])
    assert rho == -1.0
    assert p_value == 0.0
    assert spearman([1, 1, 1], [1, 2, 3]) == (None, None)


def _journey(pid, pss_total, composite, flagged=False, faculty='Engineering', orders=(1, 2, 3)):
    anchor = None
    scenarios = {
        1: 'assignment-deadline',
        2: 'sleep-decisions',
        3: 'social-interaction',
    }
    for order in orders:
        session = GameSession(
            scenario_id=scenarios[order],
            playthrough_id=pid,
            playthrough_order=order,
            anon_session_token=pid,
            completed=True,
            flagged_as_invalid=flagged,
            faculty=faculty,
            education_category='Undergraduate',
        )
        db.session.add(session)
        db.session.flush()
        db.session.add(WellbeingScore(
            session_id=session.id,
            avoidance_score=0,
            sleep_sacrifice_score=0,
            anxiety_proxy_score=0,
            social_withdrawal_score=0,
            irritability_score=0,
            catastrophising_score=0,
            resilience_failure_score=0,
            dropout_penalty=0,
            composite_index=composite,
            playthrough_composite=composite if order == 3 else None,
            risk_band='LOW',
        ))
        if order == 3:
            anchor = session
    host = anchor or session
    if pss_total is not None:
        db.session.add(PSS10Response(
            session_id=host.id,
            playthrough_id=pid,
            anon_session_token=pid,
            q1=0, q2=0, q3=0, q4=0, q5=0,
            q6=0, q7=0, q8=0, q9=0, q10=0,
            total_score=pss_total,
            stress_band='LOW',
        ))


def test_pss_comparison_keeps_finished_unflagged_journeys():
    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    app = None

    class C(Config):
        SQLALCHEMY_DATABASE_URI = 'sqlite:///' + path.replace('\\', '/')

    try:
        app = create_app(C)
        with app.app_context():
            _journey('a', 10, 1)
            _journey('b', 20, 2)
            _journey('c', 30, 3)
            _journey('fast', 0, 10, flagged=True)
            _journey('short', 40, 5, orders=(1, 2))
            db.session.commit()

            result = pss_comparison(PeriodFilter())
            assert result['n'] == 3
            assert result['rho'] == 1.0
            assert result['p'] == 0.0
            assert [row['pss'] for row in result['points']] == [10, 20, 30]

            narrowed = pss_comparison(PeriodFilter(faculty='Law'))
            assert narrowed['n'] == 0
            assert narrowed['rho'] is None
    finally:
        if app is not None:
            with app.app_context():
                db.engine.dispose()
        os.remove(path)
