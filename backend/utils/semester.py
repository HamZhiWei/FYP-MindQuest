from dataclasses import dataclass
from datetime import datetime, date, timedelta, timezone

# shortcut: fixed UTC+8, ZoneInfo('Asia/Kuala_Lumpur') if the calendar is not Malaysia
_KL = timezone(timedelta(hours=8))


@dataclass
class ResolvedPeriod:
    """How a session maps onto the academic calendar."""
    study_period: str       # teaching | midsem | study | finals
    week: int | None        # week index inside that period


def period_fields(resolved: ResolvedPeriod | None) -> dict:
    if not resolved:
        return {'study_period': None, 'semester_week': None}
    return {
        'study_period': resolved.study_period,
        'semester_week': resolved.week,
    }


def ensure_session_period(session, dt: datetime | None = None) -> dict:
    """Apply study_period / semester_week from admin calendar when not yet tagged."""
    if session.study_period is not None:
        return {
            'study_period': session.study_period,
            'semester_week': session.semester_week,
        }

    from models.semester import Semester

    tag_dt = dt or session.started_at or datetime.now(timezone.utc)
    if tag_dt.tzinfo is None:
        tag_dt = tag_dt.replace(tzinfo=timezone.utc)

    semester = Semester.current(getattr(session, 'education_category', None))
    if semester is not None and not getattr(session, 'semester_id', None):
        session.semester_id = semester.id
    resolved = resolve_from_semester(tag_dt, semester) if semester else None
    fields = period_fields(resolved)
    session.study_period = fields['study_period']
    session.semester_week = fields['semester_week']
    return fields


def period_label(study_period: str, week: int | None) -> str:
    if study_period == 'teaching' and week:
        return f'W{week}'
    if study_period == 'midsem':
        return 'Mid-sem' if week in (None, 1) else f'Mid {week}'
    if study_period == 'study':
        return 'Study' if week in (None, 1) else f'Study {week}'
    if study_period == 'finals' and week:
        return f'Final {week}'
    return '—'


def _parse_date(raw) -> date | None:
    if not raw:
        return None
    try:
        return date.fromisoformat(raw) if isinstance(raw, str) else raw
    except (ValueError, TypeError):
        return None


def _in_range(session_date: date, start_raw, end_raw) -> int | None:
    """Return 1-based week index inside an inclusive start/end range, or None."""
    start = _parse_date(start_raw)
    end = _parse_date(end_raw)
    if not start or not end or end < start:
        return None
    if start <= session_date <= end:
        return (session_date - start).days // 7 + 1
    return None


def _teaching_week(
    session_date: date,
    semester_start: date,
    semester_end: date,
    specials: list[tuple[date, date]],
) -> int | None:
    if session_date < semester_start or session_date > semester_end:
        return None
    for start, end in specials:
        if start <= session_date <= end:
            return None

    teaching_days = 0
    cursor = semester_start
    while cursor <= session_date:
        in_special = any(start <= cursor <= end for start, end in specials)
        if not in_special:
            if cursor == session_date:
                return teaching_days // 7 + 1
            teaching_days += 1
        cursor += timedelta(days=1)
    return None


def resolve_from_semester(dt: datetime, semester) -> ResolvedPeriod | None:
    """Map a timestamp onto a semester's inclusive date ranges."""
    if semester is None:
        return None
    session_date = dt.astimezone(_KL).date()

    for kind, start_raw, end_raw in (
        ('midsem', semester.midsem_start, semester.midsem_end),
        ('study', semester.study_start, semester.study_end),
        ('finals', semester.finals_start, semester.finals_end),
    ):
        week = _in_range(session_date, start_raw, end_raw)
        if week:
            return ResolvedPeriod(kind, week)

    semester_start = _parse_date(semester.semester_start)
    semester_end = _parse_date(semester.semester_end)
    if not semester_start or not semester_end:
        return None

    specials = []
    for start_raw, end_raw in (
        (semester.midsem_start, semester.midsem_end),
        (semester.study_start, semester.study_end),
        (semester.finals_start, semester.finals_end),
    ):
        start = _parse_date(start_raw)
        end = _parse_date(end_raw)
        if start and end and end >= start:
            specials.append((start, end))

    week = _teaching_week(session_date, semester_start, semester_end, specials)
    if week:
        return ResolvedPeriod('teaching', week)
    return None


def resolve_session_period(
    dt: datetime,
    week_starts: list | None = None,
    midsem_start=None,
    finals_start=None,
    midsem_weeks: int = 1,
    study_start=None,
    study_weeks: int = 1,
    finals_weeks: int = 2,
    *,
    semester_start=None,
    semester_end=None,
    midsem_end=None,
    study_end=None,
    finals_end=None,
) -> ResolvedPeriod | None:
    """
    Map a session timestamp onto the semester calendar.

    Prefer inclusive start/end ranges. Legacy week_starts + week-count windows
    still work for StudyConfig backfill.
    """
    session_date = dt.astimezone(_KL).date()

    if semester_start and semester_end:
        class _Tmp:
            pass
        tmp = _Tmp()
        tmp.semester_start = semester_start
        tmp.semester_end = semester_end
        tmp.midsem_start = midsem_start
        tmp.midsem_end = midsem_end
        tmp.study_start = study_start
        tmp.study_end = study_end
        tmp.finals_start = finals_start
        tmp.finals_end = finals_end
        return resolve_from_semester(dt, tmp)

    def _legacy_window(start_raw, weeks: int) -> int | None:
        start = _parse_date(start_raw)
        if not start or weeks < 1:
            return None
        end = start + timedelta(days=7 * weeks - 1)
        if start <= session_date <= end:
            return (session_date - start).days // 7 + 1
        return None

    for kind, start_raw, weeks in (
        ('midsem', midsem_start, midsem_weeks),
        ('study', study_start, study_weeks),
        ('finals', finals_start, finals_weeks),
    ):
        week = _legacy_window(start_raw, weeks)
        if week:
            return ResolvedPeriod(kind, week)

    if not week_starts:
        return None

    valid: list[tuple[int, date]] = []
    for i, raw in enumerate(week_starts):
        if not raw:
            continue
        d = _parse_date(raw)
        if d:
            valid.append((i + 1, d))

    if not valid:
        return None

    for week_num, start in valid:
        if start <= session_date < start + timedelta(days=7):
            return ResolvedPeriod('teaching', week_num)

    return None


def semester_week_of(dt, week_starts, midsem_start=None, finals_start=None) -> int | None:
    resolved = resolve_session_period(dt, week_starts, midsem_start, finals_start)
    if not resolved:
        return None
    if resolved.study_period == 'teaching':
        return resolved.week
    return None


def time_of_day_bucket(dt: datetime) -> str:
    hour = dt.astimezone(_KL).hour
    if 6 <= hour < 12:
        return 'morning'
    if 12 <= hour < 18:
        return 'afternoon'
    if 18 <= hour < 23:
        return 'evening'
    return 'night'
