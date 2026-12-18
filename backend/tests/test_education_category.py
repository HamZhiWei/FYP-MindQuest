import os
import tempfile

from app import create_app
from config import Config
from extensions import db
from models import GameSession


def test_diploma_profile_is_saved_and_an_unknown_level_is_not():
    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    app = None

    class C(Config):
        SQLALCHEMY_DATABASE_URI = 'sqlite:///' + path.replace('\\', '/')

    try:
        app = create_app(C)
        client = app.test_client()
        saved = client.post('/api/v1/sessions/init', json={
            'profileData': {'gender': 'Female', 'educationCategory': 'Diploma'},
        })
        assert saved.status_code == 201, saved.get_json()
        dropped = client.post('/api/v1/sessions/init', json={
            'profileData': {'gender': 'Female', 'educationCategory': 'Pre-University'},
        })
        assert dropped.status_code == 201, dropped.get_json()
        with app.app_context():
            diploma = db.session.get(GameSession, saved.get_json()['sessionId'])
            unknown = db.session.get(GameSession, dropped.get_json()['sessionId'])
            assert diploma.education_category == 'Diploma'
            assert unknown.education_category is None
    finally:
        if app is not None:
            with app.app_context():
                db.engine.dispose()
        os.remove(path)
