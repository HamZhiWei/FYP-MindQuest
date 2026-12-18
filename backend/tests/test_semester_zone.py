from datetime import datetime
from types import SimpleNamespace

from utils.semester import resolve_from_semester, time_of_day_bucket


def test_monday_morning_in_kuala_lumpur_stays_on_monday():
    semester = SimpleNamespace(
        semester_start='2026-02-23',
        semester_end='2026-06-30',
        midsem_start=None,
        midsem_end=None,
        study_start=None,
        study_end=None,
        finals_start=None,
        finals_end=None,
    )
    played = datetime.fromisoformat('2026-03-02T07:30:00+08:00')
    resolved = resolve_from_semester(played, semester)
    assert resolved is not None
    assert resolved.study_period == 'teaching'
    assert resolved.week == 2
    assert time_of_day_bucket(played) == 'morning'
