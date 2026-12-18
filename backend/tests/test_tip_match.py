import os
import tempfile

from app import create_app
from config import Config
from data.tips_defaults import LONG_TIP_TEXT, PREVIOUS_TIP_TEXT
from extensions import db
from models.wellbeing_tip import WellbeingTip
from services.tip_personalization import behaviour_distribution, personalize_tips
from services.tips import align_shipped_tips, clear_pss_mapping, list_active_tips


def test_behaviour_distribution_groups_the_scores():
    groups = behaviour_distribution({
        'avoidance': 8,
        'routine': 4.2,
        'loneliness': 1,
        'anxiety_rt': 9,
    })
    assert [group['id'] for group in groups] == ['academic', 'sleep', 'social']
    assert groups[0]['indicators'][0] == {'key': 'avoidance', 'label': 'Task avoidance', 'score': 8.0}
    assert groups[1]['indicators'][0]['label'] == 'Putting off sleep'
    assert 'anxiety_rt' not in str(groups)


def test_shipped_tips_follow_the_current_scores():
    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    app = None

    class C(Config):
        SQLALCHEMY_DATABASE_URI = 'sqlite:///' + path.replace('\\', '/')

    try:
        app = create_app(C)
        with app.app_context():
            old_sleep = PREVIOUS_TIP_TEXT[('sleep-decisions', 5)]
            old_social = PREVIOUS_TIP_TEXT[('social-interaction', 2)]
            sleep = WellbeingTip(
                scenario_id='sleep-decisions', tip_order=20, tip_text=old_sleep,
                indicator='irritability',
            )
            social = WellbeingTip(
                scenario_id='social-interaction', tip_order=20, tip_text=old_social,
                indicator='support_rejection',
            )
            db.session.add_all([sleep, social])
            db.session.commit()

            assert align_shipped_tips() == 2
            db.session.refresh(sleep)
            db.session.refresh(social)
            assert sleep.is_active is False
            assert social.is_active is False

            tagged = WellbeingTip(
                scenario_id='sleep-decisions', tip_order=99,
                tip_text='This should not lead just because of a PSS tag.',
                indicator='routine', pss_items='Q3,Q10',
            )
            db.session.add(tagged)
            db.session.commit()

            result = personalize_tips('sleep-decisions', {
                'routine': 1,
                'sleep_quality': 8,
                'recovery': 1,
            })
            assert result['focusIndicators'] == ['sleep_quality']
            assert result['rows'][0]['indicator'] == 'sleep_quality'
            assert result['rows'][0]['tipTitle'] == 'Make Sleep a Priority'
            assert 'bedtime slipped' in result['tips'][0]
            assert '7 hours' in result['rows'][0]['tipActions']
            assert result['rows'][0]['referenceUrl'].startswith('https://')
            assert 'PSS tag' not in result['tips'][0]

            both = personalize_tips('assignment-deadline', {
                'avoidance': 8,
                'sleep_sacrifice': 6,
                'social_withdrawal': 1,
            })
            assert [row['tipTitle'] for row in both['rows']] == [
                'Break It Down, Start Today',
                'Make Sleep a Priority',
            ]

            routine = db.session.execute(
                db.select(WellbeingTip).filter_by(
                    scenario_id='sleep-decisions', tip_title='Make Sleep a Priority', is_active=True,
                )
            ).scalar_one()
            routine.tip_text = next(iter(LONG_TIP_TEXT))
            db.session.commit()
            assert align_shipped_tips() == 1
            db.session.refresh(routine)
            assert routine.tip_text.startswith('This score is high when sleep')

            assert clear_pss_mapping() == 1
            db.session.refresh(tagged)
            assert tagged.pss_items is None
    finally:
        if app is not None:
            with app.app_context():
                db.engine.dispose()
        os.remove(path)


def test_archived_shipped_tip_stays_hidden():
    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    app = None

    class C(Config):
        SQLALCHEMY_DATABASE_URI = 'sqlite:///' + path.replace('\\', '/')

    try:
        app = create_app(C)
        with app.app_context():
            renamed = db.session.execute(
                db.select(WellbeingTip).filter_by(
                    scenario_id='sleep-decisions',
                    tip_title='Make Sleep a Priority',
                    is_active=True,
                )
            ).scalar_one()
            renamed.tip_title = 'Start smaller'
            db.session.commit()
            assert align_shipped_tips() == 0
            original = db.session.execute(
                db.select(WellbeingTip).filter_by(
                    scenario_id='sleep-decisions',
                    tip_title='Make Sleep a Priority',
                    is_active=True,
                )
            ).scalar_one_or_none()
            assert original is None
            renamed.is_active = False
            db.session.commit()
            assert align_shipped_tips() == 0
            original = db.session.execute(
                db.select(WellbeingTip).filter_by(
                    scenario_id='sleep-decisions',
                    tip_title='Make Sleep a Priority',
                    is_active=True,
                )
            ).scalar_one_or_none()
            assert original is None
            tip = db.session.execute(
                db.select(WellbeingTip).filter_by(
                    scenario_id='assignment-deadline',
                    tip_title='Break It Down, Start Today',
                    is_active=True,
                )
            ).scalar_one()
            tip.is_active = False
            db.session.commit()
            assert align_shipped_tips() == 0
            still = db.session.execute(
                db.select(WellbeingTip).filter_by(
                    scenario_id='assignment-deadline',
                    tip_title='Break It Down, Start Today',
                    is_active=True,
                )
            ).scalar_one_or_none()
            assert still is None
            for row in db.session.execute(
                db.select(WellbeingTip).filter_by(scenario_id='assignment-deadline', is_active=True)
            ).scalars():
                row.is_active = False
            db.session.commit()
            assert list_active_tips('assignment-deadline') == []
    finally:
        if app is not None:
            with app.app_context():
                db.engine.dispose()
        os.remove(path)
