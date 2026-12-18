import os
import tempfile
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from app import create_app
from config import Config
from extensions import db
from models import GameSession
from models.semester import Semester
from utils.semester import resolve_from_semester


def test_retry_keeps_one_score_for_the_scenario():
    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    app = None

    class C(Config):
        SQLALCHEMY_DATABASE_URI = 'sqlite:///' + path.replace('\\', '/')

    body = {
        'scenarioId': 'assignment-deadline',
        'playthroughId': 'journey-1',
        'playthroughOrder': 1,
        'anonSessionToken': 'player',
        'startedAt': '2026-03-02T07:30:00+08:00',
        'completedAt': '2026-03-02T07:40:00+08:00',
        'choices': [
            {'nodeId': 'd1', 'choiceKey': 'EARLY', 'reactionTimeMs': 3000},
            {'nodeId': 'd1a', 'choiceKey': 'REVISE_THEN_REPLY', 'reactionTimeMs': 3000},
            {'nodeId': 'd3', 'choiceKey': 'SCROLL_FIRST', 'reactionTimeMs': 3000},
            {'nodeId': 'd3a', 'choiceKey': 'AI_RUSH', 'reactionTimeMs': 3000},
        ],
    }
    try:
        app = create_app(C)
        client = app.test_client()
        first = client.post('/api/v1/sessions', json=body)
        second = client.post('/api/v1/sessions', json=body)
        assert first.status_code == 201, first.get_json()
        assert second.status_code == 201, second.get_json()
        assert second.get_json()['sessionId'] == first.get_json()['sessionId']
        stranger = dict(body, anonSessionToken='other')
        denied = client.post('/api/v1/sessions', json=stranger)
        assert denied.status_code == 403, denied.get_json()
        with app.app_context():
            rows = db.session.execute(
                db.select(GameSession).where(
                    GameSession.playthrough_id == 'journey-1',
                    GameSession.scenario_id == 'assignment-deadline',
                )
            ).scalars().all()
            assert len(rows) == 1
    finally:
        if app is not None:
            with app.app_context():
                db.engine.dispose()
        os.remove(path)


def test_stranger_cannot_take_the_secret_or_the_next_story():
    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    app = None
    assignment = [
        {'nodeId': 'd1', 'choiceKey': 'EARLY', 'reactionTimeMs': 3000},
        {'nodeId': 'd1a', 'choiceKey': 'REVISE_THEN_REPLY', 'reactionTimeMs': 3000},
        {'nodeId': 'd3', 'choiceKey': 'SCROLL_FIRST', 'reactionTimeMs': 3000},
        {'nodeId': 'd3a', 'choiceKey': 'AI_RUSH', 'reactionTimeMs': 3000},
    ]
    sleep = [
        {'nodeId': 'bedtime', 'choiceKey': 'BED_23:00', 'reactionTimeMs': 3000},
        {'nodeId': 'wake', 'choiceKey': 'WAKE_07:00', 'reactionTimeMs': 3000},
        {'nodeId': 'd1', 'choiceKey': 'BRUSH_READY', 'reactionTimeMs': 3000},
        {'nodeId': 'd2a', 'choiceKey': 'READ_THEN_SLEEP', 'reactionTimeMs': 3000},
        {'nodeId': 'd3_awake', 'choiceKey': 'LIE_NO_SCREEN', 'reactionTimeMs': 3000},
        {'nodeId': 'd4_normal', 'choiceKey': 'FRESH_BREAKFAST_GO', 'reactionTimeMs': 3000},
    ]

    class C(Config):
        SQLALCHEMY_DATABASE_URI = 'sqlite:///' + path.replace('\\', '/')

    try:
        app = create_app(C)
        client = app.test_client()
        profile = client.post('/api/v1/sessions/init', json={
            'profileData': {'faculty': 'FSKTM', 'educationCategory': 'Undergraduate'},
        })
        assert profile.status_code == 201, profile.get_json()
        session_id = profile.get_json()['sessionId']
        token = profile.get_json()['anonSessionToken']

        leaked = client.post('/api/v1/playthroughs/start', json={'sessionId': session_id})
        assert leaked.status_code == 201, leaked.get_json()
        assert leaked.get_json()['anonSessionToken'] != token

        started = client.post('/api/v1/playthroughs/start', json={
            'sessionId': session_id, 'anonSessionToken': token,
        })
        assert started.get_json()['anonSessionToken'] == token
        playthrough_id = started.get_json()['playthroughId']
        when = {
            'startedAt': '2026-03-02T07:30:00+08:00',
            'completedAt': '2026-03-02T07:40:00+08:00',
        }
        first = client.post('/api/v1/sessions', json={
            'scenarioId': 'assignment-deadline',
            'playthroughId': playthrough_id,
            'playthroughOrder': 1,
            'sessionId': session_id,
            'anonSessionToken': token,
            'choices': assignment,
            **when,
        })
        assert first.status_code == 201, first.get_json()
        stolen = client.post('/api/v1/sessions', json={
            'scenarioId': 'sleep-decisions',
            'playthroughId': playthrough_id,
            'playthroughOrder': 2,
            'anonSessionToken': 'other',
            'choices': sleep,
            **when,
        })
        assert stolen.status_code == 403, stolen.get_json()
        other = client.post('/api/v1/sessions/init', json={
            'profileData': {'faculty': 'Law', 'educationCategory': 'Undergraduate'},
        })
        assert other.status_code == 201, other.get_json()
        with_own_profile = client.post('/api/v1/sessions', json={
            'scenarioId': 'sleep-decisions',
            'playthroughId': playthrough_id,
            'playthroughOrder': 2,
            'sessionId': other.get_json()['sessionId'],
            'anonSessionToken': other.get_json()['anonSessionToken'],
            'choices': sleep,
            **when,
        })
        assert with_own_profile.status_code == 403, with_own_profile.get_json()
        with app.app_context():
            rows = db.session.execute(
                db.select(GameSession).where(
                    GameSession.playthrough_id == playthrough_id,
                    GameSession.scenario_id == 'sleep-decisions',
                )
            ).scalars().all()
            assert rows == []
    finally:
        if app is not None:
            with app.app_context():
                db.engine.dispose()
        os.remove(path)


def test_client_start_time_does_not_pick_the_week():
    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    app = None
    today = datetime.now(timezone(timedelta(hours=8))).date()
    calendar = SimpleNamespace(
        semester_start=(today - timedelta(days=21)).isoformat(),
        semester_end=(today + timedelta(days=40)).isoformat(),
        midsem_start=None,
        midsem_end=None,
        study_start=None,
        study_end=None,
        finals_start=None,
        finals_end=None,
    )
    claimed = datetime.now(timezone.utc) - timedelta(days=14)
    expected_week = resolve_from_semester(datetime.now(timezone.utc), calendar).week
    claimed_week = resolve_from_semester(claimed, calendar).week
    assert claimed_week != expected_week

    class C(Config):
        SQLALCHEMY_DATABASE_URI = 'sqlite:///' + path.replace('\\', '/')

    try:
        app = create_app(C)
        with app.app_context():
            semester = Semester.current('Undergraduate')
            semester.semester_start = calendar.semester_start
            semester.semester_end = calendar.semester_end
            db.session.commit()
        client = app.test_client()
        profile = client.post('/api/v1/sessions/init', json={
            'profileData': {'educationCategory': 'Undergraduate'},
        })
        assert profile.status_code == 201, profile.get_json()
        saved = client.post('/api/v1/sessions', json={
            'scenarioId': 'assignment-deadline',
            'sessionId': profile.get_json()['sessionId'],
            'anonSessionToken': profile.get_json()['anonSessionToken'],
            'startedAt': claimed.isoformat(),
            'completedAt': claimed.isoformat(),
            'choices': [
                {'nodeId': 'd1', 'choiceKey': 'EARLY', 'reactionTimeMs': 3000},
                {'nodeId': 'd1a', 'choiceKey': 'REVISE_THEN_REPLY', 'reactionTimeMs': 3000},
                {'nodeId': 'd3', 'choiceKey': 'SCROLL_FIRST', 'reactionTimeMs': 3000},
                {'nodeId': 'd3a', 'choiceKey': 'AI_RUSH', 'reactionTimeMs': 3000},
            ],
        })
        assert saved.status_code == 201, saved.get_json()
        with app.app_context():
            row = db.session.get(GameSession, saved.get_json()['sessionId'])
            assert row.semester_week == expected_week
    finally:
        if app is not None:
            with app.app_context():
                db.engine.dispose()
        os.remove(path)
