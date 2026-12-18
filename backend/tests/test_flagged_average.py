import os
import tempfile

from app import create_app
from config import Config
from extensions import db
from models import DecisionEvent, GameSession, WellbeingScore
from services.semester_report import (
    mode_phrase, social_indicator_rows,
    _group_rows, _insights, _score_stats, _stage_rows, _summary_from_sessions,
    _untagged_plays,
)
from services.semester_report_pdf import _BriefingPDF, render_semester_report
from services.storyline_analytics import overview, scenario_detail


def _score(session_id, composite, band):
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
        composite_index=composite,
        risk_band=band,
    )


def test_flagged_person_does_not_fill_the_semester_count():
    rows = [
        GameSession(
            scenario_id='assignment-deadline',
            anon_session_token=f'p{i}',
            flagged_as_invalid=False,
        )
        for i in range(7)
    ]
    rows.append(GameSession(
        scenario_id='assignment-deadline',
        anon_session_token='fast',
        flagged_as_invalid=True,
    ))
    lines = _insights(
        'Undergraduate', rows, [], [],
        {'started': 0, 'didNotFinishShare': 0, 'didNotFinish': 0},
        12.5,
    )
    assert any('Only 7' in line and 'provisional' in line for line in lines['limits'])


def test_flagged_people_do_not_make_a_group_look_big():
    calm = GameSession(
        scenario_id='assignment-deadline',
        anon_session_token='calm',
        faculty='FSKTM',
        flagged_as_invalid=False,
    )
    calm.wellbeing_score = _score(calm.id or 'calm', 2.0, 'LOW')
    rows = [calm]
    for index in range(8):
        fast = GameSession(
            scenario_id='assignment-deadline',
            anon_session_token=f'fast-{index}',
            faculty='FSKTM',
            flagged_as_invalid=True,
        )
        fast.wellbeing_score = _score(fast.id or f'fast-{index}', 9.0, 'HIGH')
        rows.append(fast)
    group = _group_rows(rows)[0]
    assert group['participants'] == 1
    assert _summary_from_sessions(rows)['participants'] == 1
    assert group['reliable'] is False
    assert group['avg'] == 2.0


def test_flagged_play_stays_out_of_the_average():
    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    app = None

    class C(Config):
        SQLALCHEMY_DATABASE_URI = 'sqlite:///' + path.replace('\\', '/')
        DASHBOARD_DEV_OPEN = True

    try:
        app = create_app(C)
        with app.app_context():
            calm = GameSession(
                scenario_id='assignment-deadline',
                anon_session_token='calm',
                flagged_as_invalid=False,
                study_period='teaching',
                semester_week=1,
                completed=True,
            )
            fast = GameSession(
                scenario_id='assignment-deadline',
                anon_session_token='fast',
                flagged_as_invalid=True,
                study_period='teaching',
                semester_week=1,
                completed=True,
            )
            db.session.add_all([calm, fast])
            db.session.flush()
            db.session.add(_score(calm.id, 2.0, 'LOW'))
            db.session.add(_score(fast.id, 9.0, 'HIGH'))
            db.session.add(DecisionEvent(
                session_id=calm.id, node_id='d1', choice_key='EARLY',
                reaction_time_ms=3000, sequence_index=0,
            ))
            db.session.add(DecisionEvent(
                session_id=fast.id, node_id='d1', choice_key='LAST_MINUTE',
                reaction_time_ms=200, sequence_index=0,
            ))
            db.session.commit()

            page = overview()
            assert page['flagged'] == 1
            assignment = next(
                row for row in page['scenarioComposites'] if row['scenarioId'] == 'assignment-deadline'
            )
            assert assignment['avg'] == 2.0
            assert assignment['count'] == 1
            week = next(row for row in page['weeks'] if row['label'] == 'W1')
            assert week['avg'] == 2.0
            detail = scenario_detail('assignment-deadline')
            early = next(row for row in detail['startChoices'] if row['key'] == 'EARLY')
            late = next(row for row in detail['startChoices'] if row['key'] == 'LAST_MINUTE')
            assert early['count'] == 1
            assert late['count'] == 0
            assert detail['sessions'] == 1
            assert _score_stats([calm, fast])['avg'] == 2.0
            teaching = next(row for row in _stage_rows([calm, fast]) if row['key'] == 'teaching')
            assert teaching['scored'] == 1
            assert teaching['avg'] == 2.0
            client = app.test_client()
            metrics = client.get('/api/v1/dashboard/metrics')
            assert metrics.status_code == 200, metrics.get_json()
            assert metrics.get_json()['avgComposite'] == 2.0
            trend = client.get('/api/v1/dashboard/trend')
            assert trend.status_code == 200, trend.get_json()
            week = next(row for row in trend.get_json() if row['weekLabel'] == 'W1')
            assert week['avgComposite'] == 2.0
            assert week['totalSessions'] == 1
    finally:
        if app is not None:
            with app.app_context():
                db.engine.dispose()
        os.remove(path)


def test_flagged_journey_does_not_count_as_finished():
    rows = []
    for index in range(8):
        for scenario_id in (
            'assignment-deadline', 'sleep-decisions', 'social-interaction',
        ):
            rows.append(GameSession(
                scenario_id=scenario_id,
                anon_session_token=f'fast-{index}',
                playthrough_id=f'fast-{index}',
                completed=True,
                flagged_as_invalid=True,
            ))
    rows.append(GameSession(
        scenario_id='assignment-deadline',
        anon_session_token='calm',
        playthrough_id='calm',
        completed=True,
        flagged_as_invalid=False,
    ))
    summary = _summary_from_sessions(rows)
    assert summary['participants'] == 1
    assert summary['started'] == 1
    assert summary['finishedAllThree'] == 0
    assert summary['didNotFinish'] == 1


def test_untagged_play_is_not_a_stage():
    loose = GameSession(scenario_id='assignment-deadline', anon_session_token='a')
    tagged = GameSession(
        scenario_id='assignment-deadline', anon_session_token='b', study_period='teaching',
    )
    assert _untagged_plays([loose, tagged]) == 1


def test_pdf_table_keeps_a_long_faculty_name():
    name = 'Faculty of Computer Science & Information Technology'
    pdf = _BriefingPDF('t', 's')
    pdf.add_page()
    pdf.compress = False
    pdf.table(['Faculty', 'People'], [[name, '1']], [52, 20])
    raw = bytes(pdf.output())
    assert b'Faculty of Computer Science' in raw
    assert b'Information Technology' in raw


def test_mode_phrase_uses_the_most_chosen_option():
    options = (('EARLY', 'Finish early'), ('LAST_MINUTE', 'Near the deadline'))
    assert mode_phrase(options, {'LAST_MINUTE': 3, 'EARLY': 1}) == 'Near the deadline (3 of 4)'
    assert mode_phrase(options, {}) is None
    assert mode_phrase(options, {'EARLY': 2, 'LAST_MINUTE': 2}) == 'Finish early (2 of 4)'


def test_social_line_uses_the_top_answer_per_indicator():
    rows = social_indicator_rows({
        'freq_lunch': {'C': 2},
        'freq_after_class': {'C': 2},
        'freq_campus': {'C': 1, 'B': 1},
        'lonely_left_out': {'D': 3},
    })
    assert rows[0] == ['Social frequency', 'About once a week', '5 of 6']
    assert rows[1] == ['Loneliness', 'Often', '3 of 3']


def test_findings_keep_limits_apart_from_the_highest_strain():
    calm = GameSession(
        scenario_id='assignment-deadline',
        anon_session_token='a',
        faculty='Engineering',
        flagged_as_invalid=False,
    )
    calm.wellbeing_score = _score('a', 4.0, 'MODERATE')
    social = GameSession(
        scenario_id='social-interaction',
        anon_session_token='a',
        faculty='Engineering',
        flagged_as_invalid=False,
    )
    social.wellbeing_score = _score('b', 2.0, 'LOW')
    blank = GameSession(
        scenario_id='assignment-deadline',
        anon_session_token='blank',
        faculty=None,
        flagged_as_invalid=False,
    )
    blank.wellbeing_score = _score('c', 3.0, 'LOW')
    rows = [calm, social, blank]
    got = _insights(
        'Undergraduate', rows, _stage_rows(rows), _group_rows(rows),
        {'started': 1, 'didNotFinish': 1, 'didNotFinishShare': 100.0},
        0,
    )
    assert any('Assignment has the highest mean strain' in line for line in got['findings'])
    assert any('Engineering' in line and 'fewer than 8' in line for line in got['limits'])
    assert any('Unknown' in line and 'fewer than 8' in line for line in got['limits'])
    assert not any('most strained' in line for line in got['findings'])


def test_report_pdf_marks_small_groups_and_keeps_zero_options():
    pdf = _BriefingPDF('Undergraduate semester report', 'Sem')
    pdf.compress = False
    render_semester_report(pdf, {
        'educationCategory': 'Undergraduate',
        'groupLabel': 'Faculty',
        'insights': {
            'findings': ['Assignment has the highest mean strain (4.2 from 12 scored plays).'],
            'limits': ['Only 7 Undergraduate participants this semester. Treat every figure as provisional.'],
        },
        'untagged': 28,
        'snapshot': {
            'participants': 7,
            'sessions': 28,
            'flagged': 7,
            'flaggedShare': 25.0,
            'highRisk': 1,
            'highRiskShare': 4.8,
            'scored': 21,
            'avg': 4.2,
            'started': 9,
            'finishedAllThree': 6,
            'didNotFinish': 3,
            'didNotFinishShare': 33.3,
            'scenarios': [
                {'label': 'Assignment', 'avg': 4.2, 'count': 12},
                {'label': 'Sleep', 'avg': None, 'count': 0},
                {'label': 'Social', 'avg': 2.4, 'count': 9},
            ],
        },
        'stages': [
            {'label': 'Teaching weeks', 'scored': 0, 'avg': None, 'highRiskShare': None, 'changeFromPrevious': None},
            {'label': 'Mid-sem break', 'scored': 0, 'avg': None, 'highRiskShare': None, 'changeFromPrevious': None},
            {'label': 'Study week', 'scored': 0, 'avg': None, 'highRiskShare': None, 'changeFromPrevious': None},
            {'label': 'Final exam', 'scored': 0, 'avg': None, 'highRiskShare': None, 'changeFromPrevious': None},
        ],
        'comparePrevious': None,
        'groups': [
            {
                'name': 'Faculty of Computer Science & Information Technology',
                'participants': 3,
                'reliable': False,
                'avg': 8.7,
                'scored': 1,
                'highRiskShare': 40.0,
                'worstScenario': 'Sleep',
            },
            {
                'name': 'Engineering',
                'participants': 8,
                'reliable': True,
                'avg': 4.0,
                'scored': 1,
                'highRiskShare': 0,
                'worstScenario': 'Assignment',
            },
        ],
        'choiceInsights': {
            'assignment': {
                'total': 4,
                'rows': [
                    {'label': 'Finish early', 'count': 0},
                    {'label': 'Near the deadline', 'count': 4},
                ],
            },
            'bedtime': {'total': 0, 'rows': [{'label': 'Stay up late', 'count': 0}]},
            'sleepHours': {
                'total': 2,
                'rows': [{'label': '7 h', 'count': 2}, {'label': '9 h', 'count': 0}],
            },
            'social': [{
                'label': 'Social frequency',
                'total': 27,
                'options': [
                    {'key': 'A', 'label': 'Almost every day', 'count': 0},
                    {'key': 'B', 'label': 'Several times a week', 'count': 0},
                    {'key': 'C', 'label': 'About once a week', 'count': 27},
                    {'key': 'D', 'label': 'Rarely or never', 'count': 0},
                ],
            }],
        },
    })
    raw = bytes(pdf.output())
    assert pdf.page >= 3
    assert b'Key findings' in raw
    assert b'Semester at a glance' in raw
    assert b'Scenario strain overview' in raw
    assert b'4.2   12 plays' in raw
    assert b'No scored plays' in raw
    assert b'not in a stage' in raw
    assert b'Highest-strain scenario' in raw
    assert b'Too few' in raw
    assert b'(8.7' not in raw
    assert b'4.0 \\(1 play\\)' in raw
    assert b'Faculty of Computer Science' in raw
    assert b'Finish early' in raw
    assert b'Near the deadline' in raw
    assert b'7 h' in raw
    assert b'2 nights with bedtime and wake' in raw
    assert b'Game-derived' in raw
    assert b'responses, not plays' in raw
    assert b'not a clinical assessment' in raw
    assert b'Semester-over-semester comparison' not in raw


def test_stage_line_draws_when_neighbours_have_enough_plays():
    pdf = _BriefingPDF('Diploma semester report', 'Sem')
    pdf.compress = False
    render_semester_report(pdf, {
        'educationCategory': 'Diploma',
        'groupLabel': None,
        'insights': {'findings': [], 'limits': []},
        'snapshot': {
            'participants': 8,
            'sessions': 12,
            'flagged': 0,
            'flaggedShare': 0,
            'highRisk': 0,
            'highRiskShare': 0,
            'scored': 12,
            'avg': 3.2,
            'started': 0,
            'scenarios': [
                {'label': 'Assignment', 'avg': 3.2, 'count': 6},
                {'label': 'Sleep', 'avg': None, 'count': 0},
                {'label': 'Social', 'avg': None, 'count': 0},
            ],
        },
        'stages': [
            {'label': 'Teaching weeks', 'scored': 6, 'avg': 3.2, 'highRiskShare': 0, 'changeFromPrevious': None},
            {'label': 'Mid-sem break', 'scored': 6, 'avg': 4.0, 'highRiskShare': 0, 'changeFromPrevious': 0.8},
            {'label': 'Study week', 'scored': 0, 'avg': None, 'highRiskShare': None, 'changeFromPrevious': None},
            {'label': 'Final exam', 'scored': 0, 'avg': None, 'highRiskShare': None, 'changeFromPrevious': None},
        ],
        'groups': [],
        'choiceInsights': {},
    })
    raw = bytes(pdf.output())
    assert b'Teaching weeks' in raw
    assert b'Mid-sem break' in raw
