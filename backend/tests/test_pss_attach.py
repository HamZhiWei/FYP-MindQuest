import os
import tempfile

from app import create_app
from routes.pss10 import attach_profile_pss_to_scenario_3
from config import Config
from extensions import db
from models import GameSession, PSS10Response


def test_pss_attaches_to_scenario_3_not_profile():
    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    app = None

    class C(Config):
        SQLALCHEMY_DATABASE_URI = 'sqlite:///' + path.replace('\\', '/')

    try:
        app = create_app(C)
        with app.app_context():
            profile = GameSession(scenario_id='profile', anon_session_token='player')
            third = GameSession(
                scenario_id='social-interaction',
                anon_session_token='player',
                playthrough_id='journey-1',
                playthrough_order=3,
            )
            third_again = GameSession(
                scenario_id='social-interaction',
                anon_session_token='player',
                playthrough_id='journey-1',
                playthrough_order=3,
            )
            db.session.add_all([profile, third, third_again])
            db.session.commit()
            profile_id = profile.id
            third_ids = {third.id, third_again.id}

        body = {
            'sessionId': profile_id,
            'playthroughId': 'journey-1',
            'responses': [{'questionId': i, 'answer': 0} for i in range(1, 11)],
        }
        denied = app.test_client().post(
            '/api/v1/pss10', json={**body, 'anonSessionToken': 'other'},
        )
        assert denied.status_code == 403, denied.get_json()
        res = app.test_client().post(
            '/api/v1/pss10', json={**body, 'anonSessionToken': 'player'},
        )
        assert res.status_code == 201, res.get_json()
        stranger = app.test_client().post(
            '/api/v1/pss10', json={**body, 'anonSessionToken': 'other'},
        )
        assert stranger.status_code == 403, stranger.get_json()
        duplicate = app.test_client().post(
            '/api/v1/pss10', json={**body, 'anonSessionToken': 'player'},
        )
        assert duplicate.status_code == 409, duplicate.get_json()

        with app.app_context():
            row = db.session.execute(db.select(PSS10Response)).scalar_one()
            assert row.session_id in third_ids

            profile2 = GameSession(scenario_id='profile', anon_session_token='player')
            third2 = GameSession(
                scenario_id='social-interaction',
                anon_session_token='player',
                playthrough_id='journey-2',
                playthrough_order=3,
            )
            db.session.add_all([profile2, third2])
            db.session.flush()
            db.session.add(PSS10Response(
                session_id=profile2.id,
                playthrough_id='journey-2',
                anon_session_token='player',
                **{f'q{i}': 0 for i in range(1, 11)},
            ))
            db.session.commit()
            attach_profile_pss_to_scenario_3()
            moved = db.session.execute(
                db.select(PSS10Response).filter_by(playthrough_id='journey-2')
            ).scalar_one()
            assert moved.session_id == third2.id
    finally:
        if app is not None:
            with app.app_context():
                db.engine.dispose()
        os.remove(path)
