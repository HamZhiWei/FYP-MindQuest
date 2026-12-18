import os
import tempfile

from sqlalchemy.orm.attributes import flag_modified

from app import create_app
from config import Config
from extensions import db
from models.pss_question_map import PssQuestionMap
from services.pss_config_admin import pss_config_payload, seed_pss_question_maps


def test_startup_clears_saved_indicator_links():
    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    app = None

    class C(Config):
        SQLALCHEMY_DATABASE_URI = 'sqlite:///' + path.replace('\\', '/')

    try:
        app = create_app(C)
        with app.app_context():
            row = db.session.get(PssQuestionMap, 1)
            row.indicators = ['assignment-deadline:avoidance']
            flag_modified(row, 'indicators')
            db.session.commit()
            seed_pss_question_maps()
            db.session.refresh(row)
            assert row.indicators == []
            payload = pss_config_payload()
            assert len(payload['questions']) == 10
            assert 'indicators' not in payload['questions'][0]
    finally:
        if app is not None:
            with app.app_context():
                db.engine.dispose()
        os.remove(path)


if __name__ == '__main__':
    test_startup_clears_saved_indicator_links()
    print('ok')
