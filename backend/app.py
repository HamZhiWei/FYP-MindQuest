from flask import Flask
from flask_cors import CORS
from sqlalchemy import event

from config import Config
from extensions import db
from routes.sessions import sessions_bp
from routes.pss10 import pss10_bp
from routes.auth import auth_bp
from routes.dashboard import dashboard_bp
from routes.storyline_dashboard import storyline_bp
from routes.analytics import analytics_bp
from routes.audit_routes import audit_bp
from routes.weights_routes import weights_bp
from routes.tips_routes import tips_bp
from routes.export_routes import export_bp
from routes.config_routes import config_bp
from routes.semester_routes import semesters_bp
from routes.pss_config_routes import pss_config_bp


# storyline-v2 indicator weights
_PILOT_V2_WEIGHTS = {
    'deadline': {
        'avoidance': 0.35, 'sleep_sacrifice': 0.30,
        'anxiety_rt': 0.20, 'social_withdrawal': 0.10, 'dropout': 0.05,
    },
    'sleep': {
        'routine': 0.40, 'sleep_quality': 0.35, 'recovery': 0.25,
    },
    'social': {
        'social_frequency': 0.25, 'perceived_support': 0.25,
        'belonging': 0.25, 'loneliness': 0.25,
    },
}

def _seed_weights():
    from models.scoring_weight import ScoringWeight
    existing = db.session.execute(
        db.select(ScoringWeight).filter_by(version_label='storyline-v2')
    ).scalar_one_or_none()
    if existing:
        return

    # Deactivate older active rows so v2 is the live set
    for row in db.session.execute(db.select(ScoringWeight).filter_by(is_active=True)).scalars():
        row.is_active = False

    db.session.add(ScoringWeight(
        version_label='storyline-v2',
        w_game_deadline=0.40, w_game_sleep=0.35, w_game_social=0.25,
        indicator_weights=_PILOT_V2_WEIGHTS,
        rt_threshold_low_ms=2000, rt_threshold_mid_ms=4000, rt_threshold_high_ms=7000,
        risk_band_low_max=3.5, risk_band_mod_max=6.5,
        is_active=True,
        calibration_note='Storyline-v2 defaults (Assignment/Sleep/Social Likert).',
    ))
    db.session.commit()
    print('[seed] Inserted storyline-v2 scoring weights.')


def _seed_tips():
    from services.tips import align_shipped_tips, archive_retired_indicator_tips, clear_pss_mapping
    updated = align_shipped_tips()
    if updated:
        print(f'[seed] Updated {updated} shipped wellbeing tips.')
    cleared = clear_pss_mapping()
    if cleared:
        print(f'[seed] Cleared PSS tags from {cleared} wellbeing tips.')
    retired = archive_retired_indicator_tips()
    if retired:
        print(f'[seed] Archived {retired} tips for removed indicators.')


def _ensure_schema_columns():
    """Add new columns to existing deployments (create_all won't alter tables)."""
    from sqlalchemy import inspect, text
    insp = inspect(db.engine)
    stmts = []
    dialect = db.engine.dialect.name

    def _add_column(table: str, column: str, ddl: str):
        if table not in insp.get_table_names():
            return
        cols = {c['name'] for c in insp.get_columns(table)}
        if column not in cols:
            stmts.append(f'ALTER TABLE {table} ADD COLUMN {ddl}')

    _add_column('study_config', 'midsem_start', 'midsem_start VARCHAR(10)')
    _add_column('study_config', 'finals_start', 'finals_start VARCHAR(10)')
    _add_column('game_sessions', 'study_period', 'study_period VARCHAR(10)')
    _add_column('game_sessions', 'semester_id', 'semester_id VARCHAR(36)')
    _add_column('semesters', 'midsem_after_week', 'midsem_after_week INTEGER DEFAULT 7')
    _add_column('semesters', 'midsem_weeks', 'midsem_weeks INTEGER DEFAULT 1')
    _add_column('semesters', 'midsem_start', 'midsem_start VARCHAR(10)')
    _add_column('semesters', 'study_weeks', 'study_weeks INTEGER DEFAULT 1')
    _add_column('semesters', 'study_start', 'study_start VARCHAR(10)')
    _add_column('semesters', 'finals_weeks', 'finals_weeks INTEGER DEFAULT 2')
    _add_column('semesters', 'finals_start', 'finals_start VARCHAR(10)')
    _add_column('pss_question_maps', 'prompt', 'prompt TEXT')
    _add_column('game_sessions', 'playthrough_id', 'playthrough_id VARCHAR(36)')
    _add_column('game_sessions', 'playthrough_order', 'playthrough_order SMALLINT')
    _add_column('game_sessions', 'play_mode', "play_mode VARCHAR(10) DEFAULT 'single'")
    _add_column('game_sessions', 'content_version', 'content_version VARCHAR(40)')
    _add_column('game_sessions', 'registry_version', 'registry_version VARCHAR(40)')
    _add_column('pss10_responses', 'playthrough_id', 'playthrough_id VARCHAR(36)')
    _add_column('wellbeing_tips', 'tip_title', 'tip_title VARCHAR(160)')
    _add_column('wellbeing_tips', 'tip_actions', 'tip_actions TEXT')
    _add_column('wellbeing_tips', 'reference_name', 'reference_name VARCHAR(240)')
    _add_column('wellbeing_tips', 'reference_url', 'reference_url TEXT')
    _add_column('wellbeing_scores', 'scenario_indicators', 'scenario_indicators JSON')
    _add_column('wellbeing_scores', 'playthrough_composite', 'playthrough_composite FLOAT')
    _add_column('decision_events', 'sequence_index', 'sequence_index SMALLINT')
    _add_column('game_sessions', 'education_category', 'education_category VARCHAR(20)')
    _add_column(
        'semesters',
        'education_category',
        "education_category VARCHAR(20) DEFAULT 'Undergraduate'",
    )
    _add_column('semesters', 'semester_start', 'semester_start VARCHAR(10)')
    _add_column('semesters', 'semester_end', 'semester_end VARCHAR(10)')
    _add_column('semesters', 'midsem_end', 'midsem_end VARCHAR(10)')
    _add_column('semesters', 'study_end', 'study_end VARCHAR(10)')
    _add_column('semesters', 'finals_end', 'finals_end VARCHAR(10)')

    if 'decision_events' in insp.get_table_names() and dialect == 'postgresql':
        cols = {c['name']: c for c in insp.get_columns('decision_events')}
        node = cols.get('node_id')
        if node and getattr(node.get('type'), 'length', None) and node['type'].length < 40:
            stmts.append('ALTER TABLE decision_events ALTER COLUMN node_id TYPE VARCHAR(40)')
        choice = cols.get('choice_key')
        if choice and getattr(choice.get('type'), 'length', None) and choice['type'].length < 40:
            stmts.append('ALTER TABLE decision_events ALTER COLUMN choice_key TYPE VARCHAR(40)')

    if 'wellbeing_tips' in insp.get_table_names() and dialect == 'postgresql':
        index_names = {idx['name'] for idx in insp.get_indexes('wellbeing_tips')}
        if 'uq_scenario_tip_order_active' not in index_names:
            stmts.append(
                'ALTER TABLE wellbeing_tips DROP CONSTRAINT IF EXISTS uq_scenario_tip_order'
            )
            stmts.append(
                'CREATE UNIQUE INDEX uq_scenario_tip_order_active '
                'ON wellbeing_tips (scenario_id, tip_order) WHERE is_active IS TRUE'
            )

    if stmts:
        with db.engine.begin() as conn:
            for stmt in stmts:
                conn.execute(text(stmt))
        print('[migrate] Applied schema column updates.')

    # Existing semesters without a category become Undergraduate calendars.
    if 'semesters' in insp.get_table_names():
        fresh = inspect(db.engine)
        cols = {c['name'] for c in fresh.get_columns('semesters')}
        if 'education_category' in cols:
            with db.engine.begin() as conn:
                conn.execute(text(
                    "UPDATE semesters SET education_category = 'Undergraduate' "
                    "WHERE education_category IS NULL OR education_category = ''"
                ))
        _drop_semester_week_count()
        _backfill_semester_date_ranges()


def _drop_semester_week_count():
    """Remove unused week_count; calendars use start/end date ranges only."""
    from sqlalchemy import inspect, text

    insp = inspect(db.engine)
    if 'semesters' not in insp.get_table_names():
        return
    cols = {c['name'] for c in insp.get_columns('semesters')}
    if 'week_count' not in cols:
        return

    dialect = db.engine.dialect.name
    if dialect == 'postgresql':
        with db.engine.begin() as conn:
            conn.execute(text('ALTER TABLE semesters DROP COLUMN week_count'))
        print('[migrate] Dropped week_count from semesters.')
        return

    # SQLite: rebuild without week_count (DROP COLUMN support varies by version).
    with db.engine.begin() as conn:
        conn.execute(text(
            """
            CREATE TABLE semesters_new (
                id VARCHAR(36) NOT NULL PRIMARY KEY,
                name VARCHAR(80) NOT NULL,
                education_category VARCHAR(20) NOT NULL DEFAULT 'Undergraduate',
                semester_start VARCHAR(10),
                semester_end VARCHAR(10),
                midsem_start VARCHAR(10),
                midsem_end VARCHAR(10),
                study_start VARCHAR(10),
                study_end VARCHAR(10),
                finals_start VARCHAR(10),
                finals_end VARCHAR(10),
                week_starts JSON,
                midsem_after_week INTEGER,
                midsem_weeks INTEGER,
                study_weeks INTEGER,
                finals_weeks INTEGER,
                is_current BOOLEAN NOT NULL,
                created_at DATETIME
            )
            """
        ))
        conn.execute(text(
            """
            INSERT INTO semesters_new (
                id, name, education_category,
                semester_start, semester_end,
                midsem_start, midsem_end,
                study_start, study_end,
                finals_start, finals_end,
                week_starts,
                midsem_after_week, midsem_weeks,
                study_weeks, finals_weeks,
                is_current, created_at
            )
            SELECT
                id, name, COALESCE(education_category, 'Undergraduate'),
                semester_start, semester_end,
                midsem_start, midsem_end,
                study_start, study_end,
                finals_start, finals_end,
                week_starts,
                midsem_after_week, midsem_weeks,
                study_weeks, finals_weeks,
                is_current, created_at
            FROM semesters
            """
        ))
        conn.execute(text('DROP TABLE semesters'))
        conn.execute(text('ALTER TABLE semesters_new RENAME TO semesters'))
    print('[migrate] Dropped week_count from semesters.')


def _backfill_semester_date_ranges():
    """Derive inclusive date ranges from legacy per-week calendars when missing."""
    from datetime import date, timedelta
    from models.semester import Semester

    rows = list(db.session.execute(db.select(Semester)).scalars().all())
    changed = False
    for semester in rows:
        if not semester.semester_start or not semester.semester_end:
            starts = [value for value in (semester.week_starts or []) if value]
            if starts:
                try:
                    first = date.fromisoformat(str(starts[0]))
                    last = date.fromisoformat(str(starts[-1]))
                    semester.semester_start = first.isoformat()
                    semester.semester_end = (last + timedelta(days=6)).isoformat()
                    changed = True
                except ValueError:
                    pass

        def fill_end(start_attr: str, end_attr: str, weeks_attr: str, default_weeks: int):
            nonlocal changed
            start_raw = getattr(semester, start_attr)
            end_raw = getattr(semester, end_attr)
            if start_raw and not end_raw:
                weeks = getattr(semester, weeks_attr) or default_weeks
                try:
                    start = date.fromisoformat(str(start_raw))
                    setattr(
                        semester,
                        end_attr,
                        (start + timedelta(days=7 * int(weeks) - 1)).isoformat(),
                    )
                    changed = True
                except (TypeError, ValueError):
                    pass

        fill_end('midsem_start', 'midsem_end', 'midsem_weeks', 1)
        fill_end('study_start', 'study_end', 'study_weeks', 1)
        fill_end('finals_start', 'finals_end', 'finals_weeks', 2)

    if changed:
        db.session.commit()
        print('[migrate] Backfilled semester start/end date ranges.')


def _seed_default_semester():
    """One current Undergraduate semester, and attach sessions that have no semester yet."""
    from models.game_session import GameSession
    from models.semester import DEFAULT_EDUCATION_CATEGORY, Semester

    if db.session.execute(db.select(Semester.id)).first():
        return

    semester = Semester(
        name='Semester 1',
        education_category=DEFAULT_EDUCATION_CATEGORY,
        is_current=True,
    )
    db.session.add(semester)
    db.session.flush()
    for session in db.session.execute(db.select(GameSession)).scalars():
        if not session.semester_id:
            session.semester_id = semester.id
    db.session.commit()
    print('[seed] Created Semester 1 and attached untagged sessions.')


def _wait_on_sqlite_lock():
    # Wait 5s on a locked SQLite file when a class submits together.
    engine = db.engine
    if engine.dialect.name != 'sqlite':
        return

    @event.listens_for(engine, 'connect')
    def _busy(dbapi_connection, _record):
        cursor = dbapi_connection.cursor()
        cursor.execute('PRAGMA busy_timeout=5000')
        cursor.close()


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)

    CORS(
        app,
        origins=app.config['CORS_ORIGINS'],
        allow_headers=['Content-Type', 'Authorization', 'X-Session-ID'],
    )

    # Game + shared APIs under /api/v1
    app.register_blueprint(sessions_bp,  url_prefix='/api/v1')
    app.register_blueprint(pss10_bp,     url_prefix='/api/v1')
    app.register_blueprint(auth_bp,      url_prefix='/api/v1/auth')
    app.register_blueprint(dashboard_bp, url_prefix='/api/v1/dashboard')
    app.register_blueprint(storyline_bp, url_prefix='/api/v1/dashboard')
    app.register_blueprint(analytics_bp, url_prefix='/api/v1/dashboard')
    app.register_blueprint(audit_bp,     url_prefix='/api/v1')
    app.register_blueprint(weights_bp,   url_prefix='/api/v1')
    app.register_blueprint(tips_bp,      url_prefix='/api/v1')
    app.register_blueprint(export_bp,    url_prefix='/api/v1')
    app.register_blueprint(config_bp,    url_prefix='/api/v1')
    app.register_blueprint(semesters_bp, url_prefix='/api/v1')
    app.register_blueprint(pss_config_bp, url_prefix='/api/v1')

    @app.get('/api/v1/health')
    def health():
        return {'status': 'ok', 'api': 'v1', 'contentVersion': 'storyline-v2'}

    with app.app_context():
        import models  # noqa: F401
        _wait_on_sqlite_lock()
        db.create_all()
        _ensure_schema_columns()
        from services.flag_review import backfill_flag_reviews
        backfill_flag_reviews()
        _seed_weights()
        _seed_tips()
        _seed_default_semester()
        from services.pss_config_admin import seed_pss_question_maps
        seed_pss_question_maps()
        from routes.pss10 import attach_profile_pss_to_scenario_3
        attach_profile_pss_to_scenario_3()
        from services.playthrough import drop_duplicate_scenario_saves
        drop_duplicate_scenario_saves()

    return app
