import uuid
from datetime import date, datetime, timedelta, timezone

from extensions import db

EDUCATION_CATEGORIES = ('PASUM', 'Diploma', 'Undergraduate', 'Postgraduate')
DEFAULT_EDUCATION_CATEGORY = 'Undergraduate'


def _now():
    return datetime.now(timezone.utc)


def _parse(raw) -> date | None:
    if not raw:
        return None
    try:
        return date.fromisoformat(str(raw))
    except (TypeError, ValueError):
        return None


def _weeks_in_range(start: date | None, end: date | None) -> int:
    if not start or not end or end < start:
        return 0
    return (end - start).days // 7 + 1


def _period_labels(kind: str, count: int, single: str, numbered: str) -> list[tuple[str, int, str]]:
    labels = []
    for week in range(1, count + 1):
        label = single if count == 1 else f'{numbered} {week}'
        labels.append((kind, week, label))
    return labels


def slots_from_ranges(
    semester_start: str | None,
    semester_end: str | None,
    midsem_start: str | None,
    midsem_end: str | None,
    study_start: str | None,
    study_end: str | None,
    finals_start: str | None,
    finals_end: str | None,
) -> list[tuple[str, int, str]]:
    """Build overview axis slots from inclusive date ranges."""
    start = _parse(semester_start)
    end = _parse(semester_end)
    if not start or not end or end < start:
        return []

    specials = []
    for kind, raw_start, raw_end, single, numbered in (
        ('midsem', midsem_start, midsem_end, 'Mid-sem', 'Mid'),
        ('study', study_start, study_end, 'Study', 'Study'),
        ('finals', finals_start, finals_end, 'Final', 'Final'),
    ):
        s = _parse(raw_start)
        e = _parse(raw_end)
        if s and e and e >= s:
            specials.append((s, e, kind, single, numbered))
    specials.sort(key=lambda item: item[0])

    slots: list[tuple[str, int, str]] = []
    cursor = start
    teaching = 0
    special_index = 0

    while cursor <= end:
        while (
            special_index < len(specials)
            and specials[special_index][1] < cursor
        ):
            special_index += 1

        if (
            special_index < len(specials)
            and specials[special_index][0] <= cursor <= specials[special_index][1]
        ):
            s, e, kind, single, numbered = specials[special_index]
            slots.extend(_period_labels(kind, _weeks_in_range(s, e), single, numbered))
            cursor = e + timedelta(days=1)
            special_index += 1
            continue

        next_special = (
            specials[special_index][0]
            if special_index < len(specials)
            else None
        )
        week_end = cursor + timedelta(days=6)
        if next_special and next_special <= week_end:
            if cursor < next_special:
                teaching += 1
                slots.append(('teaching', teaching, f'W{teaching}'))
            cursor = next_special
            continue

        teaching += 1
        slots.append(('teaching', teaching, f'W{teaching}'))
        cursor = week_end + timedelta(days=1)

    return slots


def default_slots() -> list[tuple[str, int, str]]:
    """Fallback axis when no semester calendar is configured."""
    slots = [('teaching', week, f'W{week}') for week in range(1, 15)]
    slots.extend(_period_labels('midsem', 1, 'Mid-sem', 'Mid'))
    slots.extend(_period_labels('study', 1, 'Study', 'Study'))
    slots.extend(_period_labels('finals', 2, 'Final', 'Final'))
    return slots


class Semester(db.Model):
    """Named semester calendar for one education category, defined by date ranges."""

    __tablename__ = 'semesters'

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = db.Column(db.String(80), nullable=False)
    education_category = db.Column(
        db.String(20), nullable=False, default=DEFAULT_EDUCATION_CATEGORY,
    )
    semester_start = db.Column(db.String(10), nullable=True)
    semester_end = db.Column(db.String(10), nullable=True)
    midsem_start = db.Column(db.String(10), nullable=True)
    midsem_end = db.Column(db.String(10), nullable=True)
    study_start = db.Column(db.String(10), nullable=True)
    study_end = db.Column(db.String(10), nullable=True)
    finals_start = db.Column(db.String(10), nullable=True)
    finals_end = db.Column(db.String(10), nullable=True)
    # Legacy columns kept for older deployments; no longer edited in the dashboard.
    week_starts = db.Column(db.JSON, nullable=True)
    midsem_after_week = db.Column(db.Integer, nullable=True)
    midsem_weeks = db.Column(db.Integer, nullable=True)
    study_weeks = db.Column(db.Integer, nullable=True)
    finals_weeks = db.Column(db.Integer, nullable=True)
    is_current = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime(timezone=True), default=_now)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'name': self.name,
            'educationCategory': self.education_category or DEFAULT_EDUCATION_CATEGORY,
            'semesterStart': self.semester_start,
            'semesterEnd': self.semester_end,
            'midsemStart': self.midsem_start,
            'midsemEnd': self.midsem_end,
            'studyStart': self.study_start,
            'studyEnd': self.study_end,
            'finalsStart': self.finals_start,
            'finalsEnd': self.finals_end,
            'isCurrent': bool(self.is_current),
            'createdAt': self.created_at.isoformat() if self.created_at else None,
        }

    def calendar_slots(self) -> list[tuple[str, int, str]]:
        return slots_from_ranges(
            self.semester_start,
            self.semester_end,
            self.midsem_start,
            self.midsem_end,
            self.study_start,
            self.study_end,
            self.finals_start,
            self.finals_end,
        )

    def synthetic_week_starts(self) -> list[str]:
        """Mondays from semester start, for legacy StudyConfig mirroring."""
        start = _parse(self.semester_start)
        end = _parse(self.semester_end)
        if not start or not end:
            return []
        rows = []
        cursor = start
        while cursor <= end:
            rows.append(cursor.isoformat())
            cursor += timedelta(days=7)
        return rows

    @staticmethod
    def current(category: str | None = None) -> 'Semester | None':
        """Current semester for one education category (one current per category)."""
        if not category or category not in EDUCATION_CATEGORIES:
            return None
        return db.session.execute(
            db.select(Semester)
            .where(Semester.is_current.is_(True))
            .where(Semester.education_category == category)
        ).scalars().first()
