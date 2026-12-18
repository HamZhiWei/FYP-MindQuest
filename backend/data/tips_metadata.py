"""Indicator labels for wellbeing tip admin + validation."""

from data.tips_defaults import VALID_SCENARIOS

SCENARIO_INDICATORS: dict[str, list[dict[str, str]]] = {
    'assignment-deadline': [
        {'key': 'avoidance',         'label': 'Task avoidance'},
        {'key': 'sleep_sacrifice',   'label': 'Sleep sacrifice'},
        {'key': 'social_withdrawal', 'label': 'Social withdrawal'},
    ],
    'sleep-decisions': [
        {'key': 'routine',       'label': 'Putting off sleep'},
        {'key': 'sleep_quality', 'label': 'Hours slept'},
        {'key': 'recovery',      'label': 'Hard to get up'},
    ],
    'social-interaction': [
        {'key': 'social_frequency',   'label': 'Social frequency'},
        {'key': 'perceived_support',  'label': 'Perceived support'},
        {'key': 'belonging',          'label': 'Belonging'},
        {'key': 'loneliness',         'label': 'Loneliness'},
    ],
}

_INDICATOR_KEYS = {
    scenario: {item['key'] for item in items}
    for scenario, items in SCENARIO_INDICATORS.items()
}


def allowed_indicators(scenario_id: str) -> set[str]:
    return _INDICATOR_KEYS.get(scenario_id, set())


def validate_tip_mapping(scenario_id: str, indicator: str | None) -> str | None:
    if scenario_id not in VALID_SCENARIOS:
        return f'Unknown scenario: {scenario_id}'

    if indicator:
        allowed = allowed_indicators(scenario_id)
        if indicator not in allowed:
            keys = ', '.join(sorted(allowed))
            return f'indicator "{indicator}" is invalid for {scenario_id} — use one of: {keys}'

    return None
