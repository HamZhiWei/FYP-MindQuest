import os
import tempfile

from sqlalchemy import text

from app import create_app
from config import Config
from extensions import db
from models.wellbeing_tip import WellbeingTip


def test_deleting_the_first_tip_keeps_one_active_tip_at_order_1():
    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    app = None

    class C(Config):
        SQLALCHEMY_DATABASE_URI = 'sqlite:///' + path.replace('\\', '/')
        DASHBOARD_DEV_OPEN = True

    try:
        app = create_app(C)
        with app.app_context():
            db.session.execute(text(
                'CREATE UNIQUE INDEX IF NOT EXISTS uq_test_active_tip_order '
                'ON wellbeing_tips (scenario_id, tip_order) WHERE is_active = 1'
            ))
            db.session.commit()
        client = app.test_client()
        scenario = 'assignment-deadline'
        created = client.put(f'/api/v1/tips/{scenario}', json={'rows': [
            {'tipText': 'First suggestion', 'tipOrder': 1, 'indicator': 'avoidance'},
            {'tipText': 'Second suggestion', 'tipOrder': 2, 'indicator': 'sleep_sacrifice'},
        ]})
        assert created.status_code == 200, created.get_json()
        rows = created.get_json()['rows']
        second = next(row for row in rows if row['tipText'] == 'Second suggestion')
        saved = client.put(f'/api/v1/tips/{scenario}', json={'rows': [{
            'id': second['id'],
            'tipText': 'Second suggestion',
            'tipOrder': 1,
            'indicator': 'sleep_sacrifice',
        }]})
        assert saved.status_code == 200, saved.get_json()
        with app.app_context():
            active = db.session.execute(
                db.select(WellbeingTip).where(
                    WellbeingTip.scenario_id == scenario,
                    WellbeingTip.is_active.is_(True),
                )
            ).scalars().all()
            assert len(active) == 1
            assert active[0].tip_order == 1
            assert active[0].tip_text == 'Second suggestion'
    finally:
        if app is not None:
            with app.app_context():
                db.engine.dispose()
        os.remove(path)
