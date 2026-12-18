"""Semester briefing for counselors: changes across stages, not a chart gallery."""

from extensions import db
from models.semester import EDUCATION_CATEGORIES, Semester
from models.game_session import GameSession
from services.storyline_analytics import (
    D1_LABELS,
    PeriodFilter,
    STORY_SCENARIOS,
    STORY_IDS,
    _choice_counts,
    _story_sessions,
    sleep_duration,
)

STAGES = (
    ('teaching', 'Teaching weeks'),
    ('midsem', 'Mid-sem break'),
    ('study', 'Study week'),
    ('finals', 'Final exam'),
)
MIN_INTERPRET = 8
MIN_STAGE = 5


def _mean(values: list[float]) -> float | None:
    if not values:
        return None
    return round(sum(values) / len(values), 2)


def _pct(part: int, whole: int) -> float | None:
    if not whole:
        return None
    return round(100.0 * part / whole, 1)


def _previous_semester(semester: Semester) -> Semester | None:
    rows = list(db.session.execute(
        db.select(Semester).where(
            Semester.education_category == semester.education_category,
            Semester.id != semester.id,
        )
    ).scalars().all())
    if semester.semester_start:
        earlier = [
            row for row in rows
            if row.semester_end and row.semester_end < semester.semester_start
        ]
        if earlier:
            return max(earlier, key=lambda row: row.semester_end or '')
    if not semester.created_at:
        return None
    earlier = [
        row for row in rows
        if row.created_at and row.created_at < semester.created_at
    ]
    if not earlier:
        return None
    return max(earlier, key=lambda row: row.created_at)


def _playthrough_progress(sessions: list[GameSession]) -> dict:
    started: dict[str, set[str]] = {}
    completed: dict[str, set[str]] = {}
    for session in sessions:
        if not session.playthrough_id:
            continue
        started.setdefault(session.playthrough_id, set()).add(session.scenario_id)
        if session.completed:
            completed.setdefault(session.playthrough_id, set()).add(session.scenario_id)
    started_n = len(started)
    finished_n = sum(1 for sid in started if completed.get(sid, set()) >= set(STORY_IDS))
    return {
        'started': started_n,
        'finishedAllThree': finished_n,
        'didNotFinish': max(0, started_n - finished_n),
        'didNotFinishShare': _pct(max(0, started_n - finished_n), started_n),
        'finishedShare': _pct(finished_n, started_n),
    }


def _in_average(session: GameSession) -> bool:
    return session.wellbeing_score is not None and not session.flagged_as_invalid


def _score_stats(sessions: list[GameSession]) -> dict:
    scores = [
        session.wellbeing_score.composite_index
        for session in sessions
        if _in_average(session)
    ]
    bands = [
        session.wellbeing_score.risk_band
        for session in sessions
        if _in_average(session)
    ]
    high = sum(1 for band in bands if band == 'HIGH')
    elevated = sum(1 for band in bands if band in ('MODERATE', 'HIGH'))
    scenarios = []
    for scenario_id, label in STORY_SCENARIOS:
        values = [
            session.wellbeing_score.composite_index
            for session in sessions
            if session.scenario_id == scenario_id and _in_average(session)
        ]
        scenarios.append({
            'scenarioId': scenario_id,
            'label': label,
            'avg': _mean(values),
            'count': len(values),
        })
    return {
        'sessions': len(sessions),
        'scored': len(scores),
        'avg': _mean(scores),
        'highRisk': high,
        'highRiskShare': _pct(high, len(bands)),
        'elevatedShare': _pct(elevated, len(bands)),
        'scenarios': scenarios,
    }


def _participants(sessions: list[GameSession]) -> int:
    return len({session.anon_session_token for session in sessions})


def _untagged_plays(sessions: list[GameSession]) -> int:
    kinds = {kind for kind, _label in STAGES}
    return sum(1 for session in sessions if session.study_period not in kinds)


def _stage_rows(sessions: list[GameSession]) -> list[dict]:
    rows = []
    previous_avg = None
    previous_scored = 0
    for kind, label in STAGES:
        matched = [session for session in sessions if session.study_period == kind]
        stats = _score_stats(matched)
        change = None
        if (
            previous_avg is not None
            and stats['avg'] is not None
            and previous_scored >= MIN_STAGE
            and stats['scored'] >= MIN_STAGE
        ):
            change = round(stats['avg'] - previous_avg, 2)
        rows.append({
            'key': kind,
            'label': label,
            'participants': _participants(matched),
            **stats,
            'changeFromPrevious': change,
        })
        previous_avg = stats['avg']
        previous_scored = stats['scored']
    return rows


def _group_rows(sessions: list[GameSession]) -> list[dict]:
    buckets: dict[str, list[GameSession]] = {}
    for session in sessions:
        name = session.faculty or 'Unknown'
        buckets.setdefault(name, []).append(session)
    rows = []
    for name, group in buckets.items():
        stats = _score_stats(group)
        worst = None
        scored_scenarios = [row for row in stats['scenarios'] if row['avg'] is not None]
        if scored_scenarios:
            worst = max(scored_scenarios, key=lambda row: row['avg'])
        counted = [session for session in group if not session.flagged_as_invalid]
        people = _participants(counted)
        rows.append({
            'name': name,
            'participants': people,
            'reliable': people >= MIN_INTERPRET,
            **stats,
            'worstScenario': worst['label'] if worst else None,
        })
    rows.sort(key=lambda row: (-row['participants'], row['name']))
    return rows


# Options every student answers. Later scenes depend on the path, so they are not compared.
_SLEEP_NIGHT = (
    ('BRUSH_READY', 'Get ready for bed'),
    ('SCROLL_HOUR', 'Scroll for about an hour'),
    ('START_NIGHT', 'Stay up late'),
)
# Three questions share each indicator. A is the low-strain end, D the high-strain end.
_SOCIAL_INDICATORS = (
    ('Social frequency', (
        ('A', 'Almost every day'),
        ('B', 'Several times a week'),
        ('C', 'About once a week'),
        ('D', 'Rarely or never'),
    ), ('freq_lunch', 'freq_after_class', 'freq_campus')),
    ('Perceived support', (
        ('A', 'Strong support'),
        ('B', 'Some support'),
        ('C', 'A little support'),
        ('D', 'Little support'),
    ), ('support_exams', 'support_personal', 'support_assignment')),
    ('Belonging', (
        ('A', 'Strong belonging'),
        ('B', 'Moderate belonging'),
        ('C', 'Slight belonging'),
        ('D', 'Little belonging'),
    ), ('belong_group', 'belong_club', 'belong_yourself')),
    ('Loneliness', (
        ('A', 'Never'),
        ('B', 'Rarely'),
        ('C', 'Sometimes'),
        ('D', 'Often'),
    ), ('lonely_left_out', 'lonely_no_one', 'lonely_clinic')),
)


def mode_choice(options, counts: dict[str, int]):
    """Most chosen option. Ties keep the listed order. Returns label, count, total."""
    total = sum(counts.get(key, 0) for key, _label in options)
    if not total:
        return None
    best = 0
    label = options[0][1]
    count = 0
    for key, name in options:
        chosen = counts.get(key, 0)
        if chosen > best:
            best = chosen
            label = name
            count = chosen
    return label, count, total


def social_indicator_rows(by_node: dict[str, dict[str, int]]) -> list[list[str]]:
    """One row per indicator: its name, the most chosen end, and that count."""
    rows = []
    for name, options, nodes in _SOCIAL_INDICATORS:
        totals = {key: 0 for key, _label in options}
        for node_id in nodes:
            for key, count in by_node.get(node_id, {}).items():
                if key in totals:
                    totals[key] += count
        found = mode_choice(options, totals)
        if found is None:
            continue
        label, count, total = found
        rows.append([name, label, f'{count} of {total}'])
    return rows


def mode_phrase(options, counts: dict[str, int]) -> str | None:
    found = mode_choice(options, counts)
    if found is None:
        return None
    label, count, total = found
    return f'{label} ({count} of {total})'


def _counts_for(rows: list[tuple[str, str, int]], node_id: str) -> dict[str, int]:
    return {key: count for node, key, count in rows if node == node_id}


def _option_table(options, counts: dict[str, int]) -> tuple[int, list[list[str]]]:
    rows = []
    total = 0
    for key, label in options:
        chosen = counts.get(key, 0)
        total += chosen
        rows.append([label, str(chosen)])
    return total, rows


def _distribution(options, counts: dict[str, int]) -> dict:
    total, rows = _option_table(options, counts)
    return {
        'total': total,
        'rows': [{'label': label, 'count': int(count)} for label, count in rows],
    }


def _social_distributions(by_node: dict[str, dict[str, int]]) -> list[dict]:
    """One indicator, three questions. Totals are responses, not plays."""
    indicators = []
    for name, options, nodes in _SOCIAL_INDICATORS:
        totals = {key: 0 for key, _label in options}
        for node_id in nodes:
            for key, count in by_node.get(node_id, {}).items():
                if key in totals:
                    totals[key] += count
        indicators.append({
            'label': name,
            'total': sum(totals.values()),
            'options': [
                {'key': key, 'label': label, 'count': totals[key]}
                for key, label in options
            ],
        })
    return indicators


def _choice_insights(period: PeriodFilter) -> dict:
    assignment_counts = _counts_for(_choice_counts('assignment-deadline', period), 'd1')
    sleep_counts = _counts_for(_choice_counts('sleep-decisions', period), 'd1')
    slept = [
        {'label': row['label'], 'count': int(row['count'])}
        for row in sleep_duration(period)
    ]
    social = _choice_counts('social-interaction', period)
    by_node: dict[str, dict[str, int]] = {}
    for node_id, key, count in social:
        by_node.setdefault(node_id, {})[key] = count
    return {
        'assignment': _distribution(D1_LABELS, assignment_counts),
        'bedtime': _distribution(_SLEEP_NIGHT, sleep_counts),
        'sleepHours': {
            'total': sum(row['count'] for row in slept),
            'rows': slept,
        },
        'social': _social_distributions(by_node),
    }


def _insights(
    category: str,
    sessions: list[GameSession],
    stages: list[dict],
    groups: list[dict],
    progress: dict,
    flagged_share: float | None,
) -> dict:
    """Observed counts in findings. Threshold cautions in limits."""
    findings: list[str] = []
    limits: list[str] = []
    if not sessions:
        return {
            'findings': [f'No {category} plays are tagged to this semester yet.'],
            'limits': [],
        }
    people = _participants([
        session for session in sessions if not session.flagged_as_invalid
    ])
    stats = _score_stats(sessions)
    ranked = [row for row in stats['scenarios'] if row['avg'] is not None and row['count']]
    if ranked:
        top = max(ranked, key=lambda row: row['avg'])
        findings.append(
            f'{top["label"]} has the highest mean strain '
            f'({top["avg"]} from {top["count"]} scored play{"s" if top["count"] != 1 else ""}).'
        )
    if stats['highRiskShare'] is not None:
        findings.append(
            f'{stats["highRisk"]} of {stats["scored"]} scored plays are high-risk '
            f'({stats["highRiskShare"]}%).'
        )
    if progress['started'] and (progress['didNotFinishShare'] or 0) > 0:
        findings.append(
            f'{progress["didNotFinish"]} of {progress["started"]} journeys did not finish '
            f'all three scenarios ({progress["didNotFinishShare"]}%).'
        )

    changes = [row for row in stages if row['changeFromPrevious'] is not None]
    if changes:
        peak = max(changes, key=lambda row: abs(row['changeFromPrevious']))
        direction = 'rose' if peak['changeFromPrevious'] > 0 else 'fell'
        idx = next(i for i, row in enumerate(stages) if row['key'] == peak['key'])
        previous = stages[idx - 1]['label'] if idx > 0 else 'the previous stage'
        findings.append(
            f'Mean strain {direction} {abs(peak["changeFromPrevious"])} from {previous} '
            f'to {peak["label"]}.'
        )
        worst_scenario = None
        worst_delta = None
        previous_scenarios = stages[idx - 1]['scenarios'] if idx else []
        for scenario_id, label in STORY_SCENARIOS:
            prev_row = next((item for item in previous_scenarios if item['scenarioId'] == scenario_id), None)
            curr_row = next((item for item in peak['scenarios'] if item['scenarioId'] == scenario_id), None)
            if (
                prev_row and curr_row
                and prev_row['avg'] is not None
                and curr_row['avg'] is not None
                and prev_row['count'] >= MIN_STAGE
                and curr_row['count'] >= MIN_STAGE
            ):
                delta = round(curr_row['avg'] - prev_row['avg'], 2)
                if worst_delta is None or delta > worst_delta:
                    worst_delta = delta
                    worst_scenario = label
        if worst_scenario and worst_delta and worst_delta > 0:
            findings.append(
                f'The largest rise into {peak["label"]} is {worst_scenario} (+{worst_delta}).'
            )

    if people < MIN_INTERPRET:
        limits.append(
            f'Only {people} {category} participant{"s" if people != 1 else ""} this semester. '
            'Treat every figure as provisional.'
        )
    flagged_n = sum(1 for session in sessions if session.flagged_as_invalid)
    if flagged_share is not None and flagged_share >= 15:
        limits.append(
            f'{flagged_share}% of sessions were too fast to trust '
            f'({flagged_n} of {len(sessions)}). Their scores stay out of the means.'
        )
    thin = [row['name'] for row in groups if not row['reliable']]
    if thin:
        shown = ', '.join(thin[:3])
        extra = f' and {len(thin) - 3} more' if len(thin) > 3 else ''
        verb = 'has' if len(thin) == 1 else 'have'
        whose = 'that group' if len(thin) == 1 else 'those groups'
        limits.append(
            f'{shown}{extra} {verb} fewer than {MIN_INTERPRET} eligible participants. '
            f'Strain figures for {whose} are not shown.'
        )
    return {'findings': findings, 'limits': limits}


def _summary_from_sessions(sessions: list[GameSession]) -> dict:
    stats = _score_stats(sessions)
    progress = _playthrough_progress([
        session for session in sessions if not session.flagged_as_invalid
    ])
    flagged = sum(1 for session in sessions if session.flagged_as_invalid)
    return {
        'participants': _participants([
            session for session in sessions if not session.flagged_as_invalid
        ]),
        'sessions': len(sessions),
        'flagged': flagged,
        'flaggedShare': _pct(flagged, len(sessions)),
        **stats,
        **progress,
    }


def semester_report(education_category: str, semester_id: str | None = None) -> dict:
    if education_category not in EDUCATION_CATEGORIES:
        raise ValueError(
            'educationCategory must be ' + ', '.join(EDUCATION_CATEGORIES),
        )

    semester = None
    if semester_id:
        semester = db.session.get(Semester, semester_id)
        if semester is None or semester.education_category != education_category:
            raise ValueError('Semester not found for this education category')
    else:
        semester = Semester.current(education_category)

    group_label = (
        'Faculty' if education_category == 'Undergraduate'
        else 'Programme' if education_category == 'PASUM'
        else None
    )
    empty = {
        'educationCategory': education_category,
        'groupLabel': group_label,
        'semester': None,
        'previousSemester': None,
        'insights': {
            'findings': [f'No {education_category} semester is set up yet.'],
            'limits': [],
        },
        'snapshot': None,
        'stages': [],
        'groups': [],
        'comparePrevious': None,
        'choiceInsights': {
            'assignment': {'total': 0, 'rows': []},
            'bedtime': {'total': 0, 'rows': []},
            'sleepHours': {'total': 0, 'rows': []},
            'social': [],
        },
    }
    if semester is None:
        return empty

    period = PeriodFilter(semester_id=semester.id, education_category=education_category)
    sessions = _story_sessions(period)
    snapshot = _summary_from_sessions(sessions)
    stages = _stage_rows(sessions)
    groups = _group_rows(sessions) if group_label else []
    insights = _insights(
        education_category,
        sessions,
        stages,
        groups,
        {
            'started': snapshot['started'],
            'didNotFinish': snapshot['didNotFinish'],
            'didNotFinishShare': snapshot['didNotFinishShare'],
        },
        snapshot['flaggedShare'],
    )

    previous = _previous_semester(semester)
    compare_previous = None
    if previous is not None:
        prev_sessions = _story_sessions(PeriodFilter(
            semester_id=previous.id,
            education_category=education_category,
        ))
        prev_summary = _summary_from_sessions(prev_sessions)
        compare_previous = {
            'id': previous.id,
            'name': previous.name,
            'participants': prev_summary['participants'],
            'avg': prev_summary['avg'],
            'highRiskShare': prev_summary['highRiskShare'],
            'didNotFinishShare': prev_summary['didNotFinishShare'],
            'deltaAvg': (
                round(snapshot['avg'] - prev_summary['avg'], 2)
                if snapshot['avg'] is not None and prev_summary['avg'] is not None
                else None
            ),
            'deltaHighRiskShare': (
                round(snapshot['highRiskShare'] - prev_summary['highRiskShare'], 1)
                if snapshot['highRiskShare'] is not None and prev_summary['highRiskShare'] is not None
                else None
            ),
            'deltaDidNotFinishShare': (
                round(snapshot['didNotFinishShare'] - prev_summary['didNotFinishShare'], 1)
                if snapshot['didNotFinishShare'] is not None and prev_summary['didNotFinishShare'] is not None
                else None
            ),
        }

    return {
        'educationCategory': education_category,
        'groupLabel': group_label,
        'semester': {
            'id': semester.id,
            'name': semester.name,
            'isCurrent': bool(semester.is_current),
        },
        'previousSemester': (
            {'id': previous.id, 'name': previous.name} if previous else None
        ),
        'insights': insights,
        'snapshot': snapshot,
        'stages': stages,
        'groups': groups,
        'untagged': _untagged_plays(sessions),
        'comparePrevious': compare_previous,
        'choiceInsights': _choice_insights(period),
    }
