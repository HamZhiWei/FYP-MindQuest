"""Aggregates for the storyline-v2 dashboard.

Counts stay in Python so SQLite and Postgres return the same JSON fields.
"""

import json
from collections import Counter
from dataclasses import dataclass

from sqlalchemy import func

from data.choice_registry_v2 import SOCIAL_NODE_INDICATOR
from extensions import db
from models import DecisionEvent, GameSession, PSS10Response, WellbeingScore
from models.semester import EDUCATION_CATEGORIES as CATEGORY_OPTIONS
from services.playthrough import sessions_for_playthrough
from services.spearman import spearman
from services.wellbeing_scorer import CLOCK_RE, _hours_asleep

STORY_SCENARIOS = (
    ('assignment-deadline', 'Assignment'),
    ('sleep-decisions', 'Sleep'),
    ('social-interaction', 'Social'),
)
STORY_IDS = tuple(scenario_id for scenario_id, _label in STORY_SCENARIOS)
SCENARIO_LABEL = dict(STORY_SCENARIOS)

ASSIGNMENT_INDICATORS = (
    ('avoidance', 'Avoidance'),
    ('sleep_sacrifice', 'Sleep sacrifice'),
    ('social_withdrawal', 'Withdrawal'),
)
SLEEP_INDICATORS = (
    ('routine', 'Putting off sleep'),
    ('sleep_quality', 'Hours slept'),
    ('recovery', 'Hard to get up'),
)
SOCIAL_INDICATORS = (
    ('social_frequency', 'Social frequency'),
    ('perceived_support', 'Perceived support'),
    ('belonging', 'Belonging'),
    ('loneliness', 'Loneliness'),
)
INDICATORS = {
    'assignment-deadline': ASSIGNMENT_INDICATORS,
    'sleep-decisions': SLEEP_INDICATORS,
    'social-interaction': SOCIAL_INDICATORS,
}

D1_LABELS = (
    ('EARLY', 'Finish early'),
    ('PLAN_AHEAD', 'Start mid-way'),
    ('ONE_WEEK', 'One week left'),
    ('LAST_MINUTE', 'Near the deadline'),
)
RISK_BANDS = ('LOW', 'MODERATE', 'HIGH')
LIKERT_KEYS = ('A', 'B', 'C', 'D')
GENDER_OPTIONS = ('Male', 'Female', 'Non-binary', 'Prefer not to say')
SLOT_KINDS = {'teaching', 'midsem', 'study', 'finals'}
EDUCATION_CATEGORIES = set(CATEGORY_OPTIONS)


@dataclass
class PeriodFilter:
    semester_id: str | None = None
    slots: list[tuple[str, int]] | None = None
    education_category: str | None = None
    faculty: str | None = None


def period_filter_from_args(args) -> PeriodFilter:
    semester_id = (args.get('semesterId') or '').strip() or None
    if semester_id == 'all':
        semester_id = None
    slots: list[tuple[str, int]] = []
    for part in (args.get('slots') or '').split(','):
        kind, _, week_text = part.strip().partition(':')
        if kind in SLOT_KINDS and week_text.isdigit():
            week = int(week_text)
            if 1 <= week <= 30:
                slots.append((kind, week))
    unique = sorted(set(slots))
    category = (args.get('educationCategory') or '').strip() or None
    if category == 'all' or category not in EDUCATION_CATEGORIES:
        category = None
    faculty = (args.get('faculty') or args.get('programme') or '').strip() or None
    if faculty == 'all':
        faculty = None
    return PeriodFilter(semester_id, unique or None, category, faculty)


def _clauses(period: PeriodFilter, scenario_id: str | None = None):
    clauses = [
        GameSession.scenario_id == scenario_id if scenario_id else GameSession.scenario_id.in_(STORY_IDS)
    ]
    if period.semester_id:
        clauses.append(GameSession.semester_id == period.semester_id)
    if period.slots:
        clauses.append(db.or_(*[
            db.and_(GameSession.study_period == kind, GameSession.semester_week == week)
            for kind, week in period.slots
        ]))
    if period.education_category:
        clauses.append(GameSession.education_category == period.education_category)
    if period.faculty:
        clauses.append(GameSession.faculty == period.faculty)
    return clauses


def _story_sessions(period: PeriodFilter) -> list[GameSession]:
    return list(db.session.execute(
        db.select(GameSession).where(*_clauses(period))
    ).scalars().all())


def _scores_for(scenario_id: str, period: PeriodFilter) -> list[WellbeingScore]:
    return list(db.session.execute(
        db.select(WellbeingScore)
        .join(GameSession, GameSession.id == WellbeingScore.session_id)
        .where(*_clauses(period, scenario_id))
        .where(GameSession.flagged_as_invalid.is_not(True))
    ).scalars().all())


def _choice_counts(scenario_id: str, period: PeriodFilter) -> list[tuple[str, str, int]]:
    rows = db.session.execute(
        db.select(DecisionEvent.node_id, DecisionEvent.choice_key, func.count())
        .join(GameSession, GameSession.id == DecisionEvent.session_id)
        .where(*_clauses(period, scenario_id))
        .where(GameSession.flagged_as_invalid.is_not(True))
        .group_by(DecisionEvent.node_id, DecisionEvent.choice_key)
    ).all()
    return [(node_id, choice_key, int(count)) for node_id, choice_key, count in rows]


def _indicator_avgs(scenario_id: str, period: PeriodFilter) -> list[dict]:
    buckets: dict[str, list[float]] = {}
    for score in _scores_for(scenario_id, period):
        raw = score.scenario_indicators or {}
        if isinstance(raw, str):
            try:
                raw = json.loads(raw)
            except json.JSONDecodeError:
                continue
        if not isinstance(raw, dict):
            continue
        for key, value in raw.items():
            try:
                buckets.setdefault(key, []).append(float(value))
            except (TypeError, ValueError):
                continue

    result = []
    for key, label in INDICATORS.get(scenario_id, ()):
        values = buckets.get(key, [])
        result.append({
            'key': key,
            'label': label,
            'avg': round(sum(values) / len(values), 2) if values else None,
        })
    return result


def _clock_hours(rows: list[tuple[str, str, int]], prefix: str) -> list[dict]:
    """Counts for every hour 00:00–23:00, including hours nobody chose."""
    hours: Counter[int] = Counter()
    token = f'{prefix}_'
    for _node_id, choice_key, count in rows:
        if not choice_key.startswith(token):
            continue
        clock = choice_key[len(token):]
        hour_text = clock.split(':', 1)[0]
        if hour_text.isdigit():
            hour = int(hour_text)
            if 0 <= hour <= 23:
                hours[hour] += count

    return [
        {'hour': hour, 'label': f'{hour:02d}:00', 'count': hours[hour]}
        for hour in range(24)
    ]


_DURATION_LABELS = (
    'Under 4', '4 h', '5 h', '6 h', '7 h', '8 h', '9 h', '10 h', '11 h', '12 h', 'Over 12',
)


def _duration_label(hours: float) -> str:
    if hours < 4:
        return 'Under 4'
    if hours > 12:
        return 'Over 12'
    return f'{int(hours)} h'


def sleep_duration(period: PeriodFilter) -> list[dict]:
    """Hours from bedtime to wake time, one count per scored play."""
    rows = db.session.execute(
        db.select(DecisionEvent.session_id, DecisionEvent.node_id, DecisionEvent.choice_key)
        .join(GameSession, GameSession.id == DecisionEvent.session_id)
        .join(WellbeingScore, WellbeingScore.session_id == GameSession.id)
        .where(*_clauses(period, 'sleep-decisions'))
        .where(GameSession.flagged_as_invalid.is_not(True))
        .where(DecisionEvent.node_id.in_(('bedtime', 'wake')))
    ).all()
    clocks: dict[str, dict[str, tuple[int, int]]] = {}
    for session_id, node_id, choice_key in rows:
        match = CLOCK_RE.match(choice_key or '')
        if not match:
            continue
        clocks.setdefault(session_id, {})[node_id] = (
            int(match.group(2)), int(match.group(3)),
        )
    counts: Counter[str] = Counter()
    for pair in clocks.values():
        bed = pair.get('bedtime')
        wake = pair.get('wake')
        if bed is None or wake is None:
            continue
        counts[_duration_label(_hours_asleep(*bed, *wake))] += 1
    return [{'label': label, 'count': int(counts[label])} for label in _DURATION_LABELS]


def _axis(period: PeriodFilter) -> list[tuple[str, int, str]]:
    from models.semester import Semester, default_slots
    if period.semester_id:
        semester = db.session.get(Semester, period.semester_id)
        if semester:
            slots = semester.calendar_slots()
            return slots or default_slots()
    if period.education_category:
        current = Semester.current(period.education_category)
        if current:
            slots = current.calendar_slots()
            return slots or default_slots()
    rows = list(db.session.execute(db.select(Semester)).scalars().all())
    for row in rows:
        slots = row.calendar_slots()
        if slots:
            return slots
    return default_slots()


def _weekly(sessions: list[GameSession], axis: list[tuple[str, int, str]]) -> list[dict]:
    rows = []
    for kind, week, label in axis:
        matched = [
            session for session in sessions
            if session.study_period == kind and session.semester_week == week
        ]
        values = [
            session.wellbeing_score.composite_index
            for session in matched
            if session.wellbeing_score is not None and not session.flagged_as_invalid
        ]
        rows.append({
            'week': week,
            'label': label,
            'sessions': len(matched),
            'avg': round(sum(values) / len(values), 2) if values else None,
        })
    return rows


def _unique_people(sessions: list[GameSession]) -> dict[str, GameSession]:
    people: dict[str, GameSession] = {}
    for session in sessions:
        people.setdefault(session.anon_session_token, session)
    return people


def _in_period(session: GameSession, period: PeriodFilter) -> bool:
    if period.semester_id and session.semester_id != period.semester_id:
        return False
    if period.slots and (session.study_period, session.semester_week) not in period.slots:
        return False
    if period.education_category and session.education_category != period.education_category:
        return False
    if period.faculty and session.faculty != period.faculty:
        return False
    return True


def pss_comparison(period: PeriodFilter | None = None) -> dict:
    """Finished journeys with a PSS-10. Flagged plays are left out."""
    period = period or PeriodFilter()
    rows = db.session.execute(
        db.select(PSS10Response).where(PSS10Response.playthrough_id.isnot(None))
    ).scalars().all()
    points = []
    seen: set[str] = set()
    for pss in rows:
        playthrough_id = pss.playthrough_id
        if not playthrough_id or playthrough_id in seen or pss.total_score is None:
            continue
        seen.add(playthrough_id)
        story = [
            session for session in sessions_for_playthrough(playthrough_id)
            if session.scenario_id in STORY_IDS
        ]
        scenario_ids = {session.scenario_id for session in story}
        anchor = next((session for session in story if session.playthrough_order == 3), None)
        if (
            len(scenario_ids) < 3
            or anchor is None
            or anchor.wellbeing_score is None
            or anchor.wellbeing_score.playthrough_composite is None
            or any(session.flagged_as_invalid for session in story)
            or any(session.wellbeing_score is None for session in story)
            or not _in_period(anchor, period)
        ):
            continue
        points.append({
            'pss': int(pss.total_score),
            'composite': float(anchor.wellbeing_score.playthrough_composite),
        })
    points.sort(key=lambda row: (row['pss'], row['composite']))
    rho, p_value = spearman(
        [row['pss'] for row in points],
        [row['composite'] for row in points],
    )
    return {'n': len(points), 'rho': rho, 'p': p_value, 'points': points}


def _ordered_counts(keys: tuple[str, ...], counter: Counter) -> list[dict]:
    seen = set(keys)
    rows = [{'name': key, 'count': int(counter.get(key, 0))} for key in keys]
    extras = [
        (name, count) for name, count in counter.items()
        if name not in seen
    ]
    extras.sort(key=lambda item: (-item[1], item[0]))
    rows.extend({'name': name, 'count': count} for name, count in extras)
    return [row for row in rows if row['count'] > 0]


def demographics(period: PeriodFilter | None = None) -> dict:
    period = period or PeriodFilter()
    people = _unique_people(_story_sessions(period))

    gender = Counter((person.gender or 'Unknown') for person in people.values())
    category = Counter(
        (person.education_category or 'Unknown') for person in people.values()
    )
    faculty = Counter(
        person.faculty
        for person in people.values()
        if person.education_category == 'Undergraduate' and person.faculty
    )
    programmes = Counter(
        person.faculty
        for person in people.values()
        if person.education_category == 'PASUM' and person.faculty
    )
    years = Counter(
        str(person.year_of_study) if person.year_of_study else 'Unknown'
        for person in people.values()
        if person.education_category == 'Undergraduate'
    )
    return {
        'participants': len(people),
        'gender': _ordered_counts(GENDER_OPTIONS, gender),
        'educationCategory': _ordered_counts(CATEGORY_OPTIONS, category),
        'yearOfStudy': [
            {'name': name, 'count': count}
            for name, count in sorted(years.items(), key=lambda item: item[0])
        ],
        'faculty': [
            {'name': name, 'count': int(count)}
            for name, count in faculty.most_common()
        ],
        'programmes': [
            {'name': name, 'count': int(count)}
            for name, count in programmes.most_common()
        ],
    }


def overview(period: PeriodFilter | None = None) -> dict:
    period = period or PeriodFilter()
    sessions = _story_sessions(period)
    people = _unique_people(sessions)

    started = {s.playthrough_id for s in sessions if s.playthrough_id}
    finished = {scenario_id: set() for scenario_id in STORY_IDS}
    for session in sessions:
        if session.completed and session.playthrough_id:
            finished[session.scenario_id].add(session.playthrough_id)

    band_counts = Counter(
        score.risk_band
        for scenario_id in STORY_IDS
        for score in _scores_for(scenario_id, period)
        if score.risk_band
    )
    composites = []
    for scenario_id, label in STORY_SCENARIOS:
        values = [score.composite_index for score in _scores_for(scenario_id, period)]
        composites.append({
            'scenarioId': scenario_id,
            'label': label,
            'avg': round(sum(values) / len(values), 2) if values else None,
            'count': len(values),
        })

    return {
        'sessions': len(sessions),
        'participants': len(people),
        'playthroughs': len(started),
        'flagged': sum(1 for session in sessions if session.flagged_as_invalid),
        'riskBands': [
            {'band': band, 'count': int(band_counts.get(band, 0))}
            for band in RISK_BANDS
        ],
        'scenarioComposites': composites,
        'funnel': [
            {'scenarioId': scenario_id, 'label': label, 'count': len(finished[scenario_id])}
            for scenario_id, label in STORY_SCENARIOS
        ],
        'weeks': _weekly(sessions, _axis(period)),
    }


def scenario_detail(scenario_id: str, period: PeriodFilter | None = None) -> dict | None:
    if scenario_id not in SCENARIO_LABEL:
        return None

    period = period or PeriodFilter()
    choices = _choice_counts(scenario_id, period)
    scores = _scores_for(scenario_id, period)
    composite_values = [score.composite_index for score in scores]

    start_counts = {key: 0 for key, _label in D1_LABELS}
    if scenario_id == 'assignment-deadline':
        for node_id, choice_key, count in choices:
            if node_id == 'd1' and choice_key in start_counts:
                start_counts[choice_key] += count

    likert = []
    if scenario_id == 'social-interaction':
        totals = {
            key: {option: 0 for option in LIKERT_KEYS}
            for key, _label in SOCIAL_INDICATORS
        }
        for node_id, choice_key, count in choices:
            indicator = SOCIAL_NODE_INDICATOR.get(node_id)
            if indicator in totals and choice_key in totals[indicator]:
                totals[indicator][choice_key] += count
        likert = [
            {'key': key, 'label': label, 'counts': totals[key]}
            for key, label in SOCIAL_INDICATORS
        ]

    return {
        'scenarioId': scenario_id,
        'label': SCENARIO_LABEL[scenario_id],
        'sessions': len(scores),
        'avgComposite': round(sum(composite_values) / len(composite_values), 2) if composite_values else None,
        'indicators': _indicator_avgs(scenario_id, period),
        'startChoices': [
            {'key': key, 'label': label, 'count': start_counts[key]}
            for key, label in D1_LABELS
        ],
        'bedtime': _clock_hours(choices, 'BED') if scenario_id == 'sleep-decisions' else [],
        'wake': _clock_hours(choices, 'WAKE') if scenario_id == 'sleep-decisions' else [],
        'duration': sleep_duration(period) if scenario_id == 'sleep-decisions' else [],
        'likert': likert,
    }
