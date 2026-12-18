"""Select wellbeing tips from the highest game indicators."""

from data.tips_defaults import VALID_SCENARIOS
from models.wellbeing_score import WellbeingScore
from services.playthrough import sessions_for_playthrough
from services.tips import list_active_tips

ELEVATED_THRESHOLD = 3.0   # 0–10 scale; indicators at or above this are "focus areas"
TOP_INDICATOR_COUNT = 2
MAX_TIPS = 3

# One shipped suggestion covers the related scores in that area.
_INDICATOR_GROUPS = (
    frozenset({'avoidance'}),
    frozenset({'sleep_sacrifice', 'routine', 'sleep_quality', 'recovery'}),
    frozenset({'social_withdrawal', 'social_frequency'}),
    frozenset({'loneliness', 'belonging'}),
    frozenset({'perceived_support'}),
)

INDICATOR_LABELS = {
    'avoidance':          'task avoidance',
    'sleep_sacrifice':    'sleep sacrifice',
    'anxiety_rt':         'time pressure / anxiety',
    'social_withdrawal':  'social withdrawal',
    'dropout':            'task disengagement',
    'routine':            'putting off sleep',
    'sleep_quality':      'hours slept',
    'recovery':           'getting up',
    'irritability':       'irritability',
    'support_rejection':  'support rejection',
    'catastrophising':    'catastrophising',
    'resilience_failure': 'resilience',
    # storyline-v2 social likert indicators
    'social_frequency':   'social interaction frequency',
    'perceived_support':  'perceived social support',
    'belonging':          'sense of belonging',
    'loneliness':         'loneliness',
}

_RETIRED_INDICATORS = {'anxiety_rt', 'dropout'}


def indicators_for_session(scenario_id: str, wellbeing: WellbeingScore) -> dict[str, float]:
    if wellbeing.scenario_indicators:
        return {
            k: float(v)
            for k, v in wellbeing.scenario_indicators.items()
            if k not in _RETIRED_INDICATORS
        }

    # Legacy sessions scored before scenario_indicators column existed
    if scenario_id == 'assignment-deadline':
        return {
            'avoidance':         wellbeing.avoidance_score,
            'sleep_sacrifice':   wellbeing.sleep_sacrifice_score,
            'social_withdrawal': wellbeing.social_withdrawal_score,
        }
    if scenario_id == 'sleep-decisions':
        return {
            'routine':       wellbeing.sleep_sacrifice_score,
            'sleep_quality': wellbeing.sleep_sacrifice_score,
            'recovery':      wellbeing.sleep_sacrifice_score,
        }
    return {
        'social_frequency':  wellbeing.social_withdrawal_score,
        'perceived_support': wellbeing.resilience_failure_score,
        'belonging':         wellbeing.catastrophising_score,
        'loneliness':        wellbeing.social_withdrawal_score,
    }


def focus_indicators(scenario_indicators: dict[str, float]) -> list[str]:
    ranked = sorted(scenario_indicators.items(), key=lambda x: x[1], reverse=True)
    elevated = [k for k, v in ranked if v >= ELEVATED_THRESHOLD]
    if len(elevated) >= 1:
        return elevated[:TOP_INDICATOR_COUNT]
    return [k for k, _ in ranked[:TOP_INDICATOR_COUNT]]


def _same_group(left: str | None, right: str | None) -> bool:
    if not left or not right:
        return False
    return any(left in group and right in group for group in _INDICATOR_GROUPS)


def _focus_index(indicator: str | None, focus: list[str]) -> int | None:
    for index, key in enumerate(focus):
        if indicator == key or _same_group(indicator, key):
            return index
    return None


def _tip_sort_key(tip: dict, focus: list[str]) -> tuple:
    index = _focus_index(tip.get('indicator'), focus)
    return (0 if index is None else -1, 99 if index is None else index, tip.get('tipOrder', 99))


def _label(key: str | None) -> str:
    if not key:
        return ''
    return INDICATOR_LABELS.get(key, key.replace('_', ' '))


def _heading(key: str | None) -> str:
    text = _label(key)
    return text[:1].upper() + text[1:] if text else ''


_BEHAVIOUR_GROUPS = (
    ('academic', 'Academic behaviour', ('avoidance',)),
    ('sleep', 'Sleep behaviour', ('sleep_sacrifice', 'routine', 'sleep_quality', 'recovery')),
    ('social', 'Social behaviour', (
        'social_withdrawal', 'social_frequency', 'perceived_support', 'belonging', 'loneliness',
    )),
)


def behaviour_distribution(indicators: dict[str, float]) -> list[dict]:
    """Indicator scores grouped into academic, sleep, and social behaviour."""
    groups = []
    for group_id, label, keys in _BEHAVIOUR_GROUPS:
        rows = [
            {'key': key, 'label': _heading(key), 'score': round(float(indicators[key]), 1)}
            for key in keys
            if key in indicators
        ]
        if rows:
            groups.append({'id': group_id, 'label': label, 'indicators': rows})
    return groups


def _select_tips(all_tips: list[dict], focus: list[str]) -> list[dict]:
    """One suggestion per high score, skipping a second copy of the same title."""
    ranked = sorted(all_tips, key=lambda t: _tip_sort_key(t, focus))
    selected = []
    seen_titles: set[str] = set()
    seen_focus: set[int] = set()
    for tip in ranked:
        index = _focus_index(tip.get('indicator'), focus)
        if index is None:
            continue
        title = (tip.get('tipTitle') or tip.get('tipText') or '').strip()
        if not title or title in seen_titles or index in seen_focus:
            continue
        seen_titles.add(title)
        seen_focus.add(index)
        label_key = focus[index]
        selected.append({**tip, 'indicator': label_key, 'indicatorLabel': _heading(label_key)})
        if len(selected) >= MAX_TIPS:
            break
    return selected


def personalize_tips(scenario_id: str, scenario_indicators: dict[str, float]) -> dict:
    all_tips = list_active_tips(scenario_id)
    if not all_tips:
        return {'tips': [], 'focusIndicators': [], 'focusLabels': []}

    focus = focus_indicators(scenario_indicators)
    focus_labels = [_label(k) for k in focus]
    selected = _select_tips(all_tips, focus)

    return {
        'tips':            [t['tipText'] for t in selected],
        'focusIndicators': focus,
        'focusLabels':     focus_labels,
        'rows':            selected,
    }


def merge_playthrough_indicators(sessions) -> dict[str, float]:
    """Worst-case indicator across all scenarios in a journey."""
    merged: dict[str, float] = {}
    for session in sessions:
        ws = session.wellbeing_score
        if not ws:
            continue
        for key, value in indicators_for_session(session.scenario_id, ws).items():
            merged[key] = max(merged.get(key, 0.0), float(value))
    return merged


def personalize_playthrough(playthrough_id: str) -> dict:
    sessions = sessions_for_playthrough(playthrough_id)
    merged = merge_playthrough_indicators(sessions)
    if not merged:
        return {'tips': [], 'focusIndicators': [], 'focusLabels': [], 'behaviours': []}

    all_tips: list[dict] = []
    for scenario_id in VALID_SCENARIOS:
        for tip in list_active_tips(scenario_id):
            all_tips.append({**tip, 'scenarioId': scenario_id})

    focus = focus_indicators(merged)
    focus_labels = [_label(k) for k in focus]
    selected = _select_tips(all_tips, focus)

    return {
        'tips':            [t['tipText'] for t in selected],
        'focusIndicators': focus,
        'focusLabels':     focus_labels,
        'rows':            selected,
        'behaviours':      behaviour_distribution(merged),
    }
