"""Validate storyline-v2 scenario submit payloads before scoring."""

from __future__ import annotations

import re

from data.choice_registry_v2 import CHOICE_REGISTRY, SOCIAL_NODE_INDICATOR

CLOCK_RE = re.compile(r'^(BED|WAKE)_(\d{2}):(\d{2})$')

ASSIGNMENT_LEN = 4
SLEEP_LEN = 6
SOCIAL_LEN = 12

SOCIAL_REQUIRED_NODES = set(SOCIAL_NODE_INDICATOR.keys())


def _require_registered(scenario_id: str, choices: list[dict]) -> str | None:
    registry = CHOICE_REGISTRY.get(scenario_id, {})
    for choice in choices:
        node_id = choice['nodeId']
        choice_key = choice['choiceKey']
        if choice_key not in registry.get(node_id, {}):
            return f'unknown choiceKey {choice_key} for {node_id}'
    return None


def validate_choices(scenario_id: str, choices: list[dict]) -> str | None:
    """Return an error message, or None if valid."""
    if not isinstance(choices, list):
        return 'choices must be an array'
    if not choices:
        return 'choices must not be empty'

    for i, choice in enumerate(choices):
        if not isinstance(choice, dict):
            return f'choices[{i}] must be an object'
        if not choice.get('nodeId'):
            return f'choices[{i}] requires nodeId'
        if not choice.get('choiceKey'):
            return f'choices[{i}] requires choiceKey'

    if scenario_id == 'assignment-deadline':
        return _validate_assignment(choices)
    if scenario_id == 'sleep-decisions':
        return _validate_sleep(choices)
    if scenario_id == 'social-interaction':
        return _validate_social(choices)
    return f'Unknown scenarioId: {scenario_id}'


def _validate_assignment(choices: list[dict]) -> str | None:
    if len(choices) != ASSIGNMENT_LEN:
        return f'assignment-deadline expects {ASSIGNMENT_LEN} choices, got {len(choices)}'

    node_ids = [c.get('nodeId') for c in choices]
    if node_ids[0] != 'd1':
        return 'assignment-deadline first nodeId must be d1'
    if node_ids[1] not in {'d1a', 'd1b', 'd1c'}:
        return 'assignment-deadline second nodeId must be d1a, d1b, or d1c'
    if node_ids[2] != 'd3':
        return 'assignment-deadline third nodeId must be d3'
    if node_ids[3] not in {'d3a', 'd3b', 'd3c'}:
        return 'assignment-deadline fourth nodeId must be d3a, d3b, or d3c'
    return _require_registered('assignment-deadline', choices)


def _validate_sleep(choices: list[dict]) -> str | None:
    if len(choices) != SLEEP_LEN:
        return f'sleep-decisions expects {SLEEP_LEN} choices, got {len(choices)}'
    if choices[0].get('nodeId') != 'bedtime':
        return 'sleep-decisions first nodeId must be bedtime'
    if choices[1].get('nodeId') != 'wake':
        return 'sleep-decisions second nodeId must be wake'

    bed = CLOCK_RE.match(str(choices[0].get('choiceKey', '')))
    wake = CLOCK_RE.match(str(choices[1].get('choiceKey', '')))
    if not bed or bed.group(1) != 'BED':
        return 'bedtime choiceKey must look like BED_HH:MM'
    if not wake or wake.group(1) != 'WAKE':
        return 'wake choiceKey must look like WAKE_HH:MM'

    hh, mm = int(bed.group(2)), int(bed.group(3))
    if hh > 23 or mm > 59:
        return 'invalid BED time'
    hh, mm = int(wake.group(2)), int(wake.group(3))
    if hh > 23 or mm > 59:
        return 'invalid WAKE time'
    return _require_registered('sleep-decisions', choices[2:])


def _validate_social(choices: list[dict]) -> str | None:
    if len(choices) != SOCIAL_LEN:
        return f'social-interaction expects {SOCIAL_LEN} choices, got {len(choices)}'

    seen: set[str] = set()
    for choice in choices:
        node_id = choice['nodeId']
        key = choice['choiceKey']
        if node_id not in SOCIAL_REQUIRED_NODES:
            return f'unexpected social nodeId: {node_id}'
        if node_id in seen:
            return f'duplicate social nodeId: {node_id}'
        if key not in {'A', 'B', 'C', 'D'}:
            return f'social choiceKey must be A–D, got {key}'
        seen.add(node_id)

    missing = SOCIAL_REQUIRED_NODES - seen
    if missing:
        return f'missing social nodeIds: {", ".join(sorted(missing))}'
    return None
