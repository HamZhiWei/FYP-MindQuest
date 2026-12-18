import os
import tempfile
from datetime import datetime, timedelta, timezone

from app import create_app
from config import Config
from extensions import db
from models import GameSession, PSS10Response, WellbeingScore
from routes.analytics import _indicator_r, _spearman_rho
from services.playthrough import drop_duplicate_scenario_saves
from sqlalchemy import text


def test_tied_scores_keep_the_same_rho():
    same_pairs = _spearman_rho([10, 10, 30], [5, 1, 9])
    swapped = _spearman_rho([10, 10, 30], [1, 5, 9])
    assert same_pairs == swapped


def _score(session_id, avoidance):
    return WellbeingScore(
        session_id=session_id,
        avoidance_score=avoidance,
        sleep_sacrifice_score=0,
        anxiety_proxy_score=0,
        social_withdrawal_score=0,
        irritability_score=0,
        catastrophising_score=0,
        resilience_failure_score=0,
        dropout_penalty=0,
        composite_index=avoidance,
        risk_band='LOW',
    )


def test_avoidance_uses_the_assignment_story_and_old_duplicates_drop():
    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    app = None

    class C(Config):
        SQLALCHEMY_DATABASE_URI = 'sqlite:///' + path.replace('\\', '/')

    try:
        app = create_app(C)
        with app.app_context():
            assert db.session.execute(text('PRAGMA busy_timeout')).scalar() == 5000
            for i, avoidance, pss_total in ((1, 0, 0), (2, 10, 40)):
                play = f'j{i}'
                started = datetime(2026, 3, 2, tzinfo=timezone.utc)
                assignment = GameSession(
                    scenario_id='assignment-deadline',
                    playthrough_id=play,
                    anon_session_token='player',
                    flagged_as_invalid=False,
                    created_at=started,
                )
                social = GameSession(
                    scenario_id='social-interaction',
                    playthrough_id=play,
                    anon_session_token='player',
                    flagged_as_invalid=False,
                    created_at=started,
                )
                extra = GameSession(
                    scenario_id='assignment-deadline',
                    playthrough_id=play,
                    anon_session_token='player',
                    flagged_as_invalid=False,
                    created_at=started + timedelta(seconds=5),
                )
                db.session.add_all([assignment, social, extra])
                db.session.flush()
                db.session.add(_score(assignment.id, avoidance))
                db.session.add(_score(social.id, 5))
                db.session.add(_score(extra.id, 99))
                form = PSS10Response(
                    session_id=extra.id,
                    playthrough_id=play,
                    anon_session_token='player',
                    **{f'q{n}': 0 for n in range(1, 11)},
                )
                form.total_score = pss_total
                db.session.add(form)
            db.session.commit()
            assert drop_duplicate_scenario_saves() == 2
            kept_form = db.session.execute(
                db.select(PSS10Response).where(PSS10Response.playthrough_id == 'j2')
            ).scalar_one()
            assert kept_form.total_score == 40
            assert _indicator_r(
                'assignment-deadline', 'avoidance_score', 'all', 'full', None,
            ) == 1.0
    finally:
        if app is not None:
            with app.app_context():
                db.engine.dispose()
        os.remove(path)
