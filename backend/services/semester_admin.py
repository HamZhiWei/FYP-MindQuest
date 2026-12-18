"""Create and edit named semesters, and tag sessions onto them."""

from datetime import date

from sqlalchemy import func

from extensions import db
from models.game_session import GameSession
from models.semester import (
    DEFAULT_EDUCATION_CATEGORY,
    EDUCATION_CATEGORIES,
    Semester,
)
from models.study_config import StudyConfig
from utils.audit import write_audit
from utils.semester import resolve_from_semester


def _clean_name(raw) -> str:
    name = (raw or '').strip()
    if not name:
        raise ValueError('Semester name is required')
    if len(name) > 80:
        raise ValueError('Semester name must be 80 characters or fewer')
    return name


def _clean_optional_date(raw, label: str) -> str | None:
    if raw is None or raw == '':
        return None
    try:
        return date.fromisoformat(str(raw)).isoformat()
    except ValueError:
        raise ValueError(f'{label} is not a valid date (YYYY-MM-DD)')


def _clean_education_category(raw) -> str:
    category = (raw or '').strip()
    if category not in EDUCATION_CATEGORIES:
        raise ValueError(
            'educationCategory must be ' + ', '.join(EDUCATION_CATEGORIES),
        )
    return category


def _parse(raw: str | None) -> date | None:
    if not raw:
        return None
    return date.fromisoformat(raw)


def _validate_calendar(
    semester_start: str | None,
    semester_end: str | None,
    midsem_start: str | None,
    midsem_end: str | None,
    study_start: str | None,
    study_end: str | None,
    finals_start: str | None,
    finals_end: str | None,
) -> None:
    sem_s = _parse(semester_start)
    sem_e = _parse(semester_end)
    if bool(sem_s) != bool(sem_e):
        raise ValueError('Semester start and end dates are both required')
    if sem_s and sem_e and sem_e < sem_s:
        raise ValueError('Semester end must be on or after semester start')

    def check_pair(label: str, start_raw: str | None, end_raw: str | None):
        start = _parse(start_raw)
        end = _parse(end_raw)
        if bool(start) != bool(end):
            raise ValueError(f'{label} start and end dates are both required')
        if not start or not end:
            return
        if end < start:
            raise ValueError(f'{label} end must be on or after start')
        if sem_s and sem_e and (start < sem_s or end > sem_e):
            raise ValueError(f'{label} must sit inside the semester date range')

    check_pair('Mid-sem break', midsem_start, midsem_end)
    check_pair('Study week', study_start, study_end)
    check_pair('Final exam', finals_start, finals_end)


def _mirror_current(semester: Semester) -> None:
    if not semester.is_current:
        return
    cfg = StudyConfig.get()
    cfg.semester_weeks = semester.synthetic_week_starts() or None
    cfg.midsem_start = semester.midsem_start
    cfg.finals_start = semester.finals_start


def _escape_like(term: str) -> str:
    return term.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')


def list_semesters(
    education_category: str | None = None,
    q: str | None = None,
    page: int | None = None,
    per_page: int = 5,
) -> dict:
    query = db.select(Semester)
    if education_category in EDUCATION_CATEGORIES:
        query = query.where(Semester.education_category == education_category)
    term = (q or '').strip()
    if term:
        query = query.where(
            Semester.name.ilike(f'%{_escape_like(term)}%', escape='\\'),
        )
    query = query.order_by(Semester.created_at.desc())
    total = int(db.session.scalar(
        db.select(func.count()).select_from(query.order_by(None).subquery())
    ) or 0)

    if page is None:
        rows = db.session.execute(query).scalars().all()
        return {
            'semesters': [row.to_dict() for row in rows],
            'page': 1,
            'pages': 1,
            'total': total,
            'perPage': total,
        }

    page = max(1, int(page))
    per_page = min(50, max(1, int(per_page)))
    pages = max(1, (total + per_page - 1) // per_page) if total else 1
    page = min(page, pages) if total else 1
    rows = db.session.execute(
        query.offset((page - 1) * per_page).limit(per_page)
    ).scalars().all()
    return {
        'semesters': [row.to_dict() for row in rows],
        'page': page,
        'pages': pages,
        'total': total,
        'perPage': per_page,
    }


def _apply_calendar(semester: Semester, data: dict) -> None:
    semester_start = (
        _clean_optional_date(data.get('semesterStart'), 'Semester start')
        if 'semesterStart' in data else semester.semester_start
    )
    semester_end = (
        _clean_optional_date(data.get('semesterEnd'), 'Semester end')
        if 'semesterEnd' in data else semester.semester_end
    )
    midsem_start = (
        _clean_optional_date(data.get('midsemStart'), 'Mid-sem start')
        if 'midsemStart' in data else semester.midsem_start
    )
    midsem_end = (
        _clean_optional_date(data.get('midsemEnd'), 'Mid-sem end')
        if 'midsemEnd' in data else semester.midsem_end
    )
    study_start = (
        _clean_optional_date(data.get('studyStart'), 'Study week start')
        if 'studyStart' in data else semester.study_start
    )
    study_end = (
        _clean_optional_date(data.get('studyEnd'), 'Study week end')
        if 'studyEnd' in data else semester.study_end
    )
    finals_start = (
        _clean_optional_date(data.get('finalsStart'), 'Final exam start')
        if 'finalsStart' in data else semester.finals_start
    )
    finals_end = (
        _clean_optional_date(data.get('finalsEnd'), 'Final exam end')
        if 'finalsEnd' in data else semester.finals_end
    )

    _validate_calendar(
        semester_start, semester_end,
        midsem_start, midsem_end,
        study_start, study_end,
        finals_start, finals_end,
    )

    semester.semester_start = semester_start
    semester.semester_end = semester_end
    semester.midsem_start = midsem_start
    semester.midsem_end = midsem_end
    semester.study_start = study_start
    semester.study_end = study_end
    semester.finals_start = finals_start
    semester.finals_end = finals_end


def create_semester(
    name: str,
    actor: str,
    education_category: str | None = None,
    data: dict | None = None,
) -> Semester:
    category = _clean_education_category(
        education_category or DEFAULT_EDUCATION_CATEGORY,
    )
    semester = Semester(
        name=_clean_name(name),
        education_category=category,
        is_current=Semester.current(category) is None,
    )
    if data:
        _apply_calendar(semester, data)
    db.session.add(semester)
    _mirror_current(semester)
    write_audit(
        'SEMESTER_CREATED',
        entity_type='semesters',
        entity_id=semester.id,
        performed_by=actor,
        details=semester.to_dict(),
    )
    db.session.commit()
    return semester


def update_semester(semester: Semester, data: dict, actor: str) -> Semester:
    if 'name' in data:
        semester.name = _clean_name(data.get('name'))
    if 'educationCategory' in data:
        semester.education_category = _clean_education_category(data.get('educationCategory'))
    _apply_calendar(semester, data)
    _mirror_current(semester)
    write_audit(
        'SEMESTER_UPDATED',
        entity_type='semesters',
        entity_id=semester.id,
        performed_by=actor,
        details=semester.to_dict(),
    )
    db.session.commit()
    return semester


def set_current(semester: Semester, actor: str) -> Semester:
    category = semester.education_category or DEFAULT_EDUCATION_CATEGORY
    for row in db.session.execute(
        db.select(Semester).where(Semester.education_category == category)
    ).scalars():
        row.is_current = row.id == semester.id
    _mirror_current(semester)
    write_audit(
        'SEMESTER_CURRENT',
        entity_type='semesters',
        entity_id=semester.id,
        performed_by=actor,
        details={'name': semester.name, 'educationCategory': category},
    )
    db.session.commit()
    return semester


def backfill_semester(semester: Semester, actor: str) -> int:
    """Tag sessions for this semester's education category by play date."""
    updated = 0
    category = semester.education_category or DEFAULT_EDUCATION_CATEGORY
    sessions = db.session.execute(db.select(GameSession)).scalars().all()
    for session in sessions:
        if session.semester_id and session.semester_id != semester.id:
            continue
        if (session.education_category or '') != category:
            continue
        if not session.started_at:
            continue
        resolved = resolve_from_semester(session.started_at, semester)
        if not resolved or not resolved.week:
            continue
        session.semester_id = semester.id
        session.study_period = resolved.study_period
        session.semester_week = resolved.week
        if session.pss10_response:
            session.pss10_response.semester_week = resolved.week
        updated += 1
    write_audit(
        'SEMESTER_BACKFILL',
        entity_type='semesters',
        entity_id=semester.id,
        performed_by=actor,
        details={'updated': updated, 'educationCategory': category},
    )
    db.session.commit()
    return updated
