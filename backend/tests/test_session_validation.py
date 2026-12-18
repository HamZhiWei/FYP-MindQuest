from services.session_validation import validate_choices


def test_social_rejects_short_payload():
    err = validate_choices('social-interaction', [
        {'nodeId': 'freq_lunch', 'choiceKey': 'A', 'reactionTimeMs': 1},
    ])
    assert err is not None
    assert '12' in err


def test_unknown_choice_key_is_rejected():
    assignment = validate_choices('assignment-deadline', [
        {'nodeId': 'd1', 'choiceKey': 'NOPE'},
        {'nodeId': 'd1a', 'choiceKey': 'REVISE_THEN_REPLY'},
        {'nodeId': 'd3', 'choiceKey': 'SCROLL_FIRST'},
        {'nodeId': 'd3a', 'choiceKey': 'AI_RUSH'},
    ])
    assert assignment is not None and 'NOPE' in assignment

    sleep = validate_choices('sleep-decisions', [
        {'nodeId': 'bedtime', 'choiceKey': 'BED_23:00'},
        {'nodeId': 'wake', 'choiceKey': 'WAKE_07:00'},
        {'nodeId': 'd1', 'choiceKey': 'NOPE'},
        {'nodeId': 'd2a', 'choiceKey': 'READ_THEN_SLEEP'},
        {'nodeId': 'd3_awake', 'choiceKey': 'LIE_NO_SCREEN'},
        {'nodeId': 'd4_normal', 'choiceKey': 'FRESH_BREAKFAST_GO'},
    ])
    assert sleep is not None and 'NOPE' in sleep


def test_assignment_rejects_wrong_length():
    err = validate_choices('assignment-deadline', [])
    assert err is not None


def test_sleep_rejects_bad_clock_key():
    choices = [
        {'nodeId': 'bedtime', 'choiceKey': 'BEDTIME', 'reactionTimeMs': 1},
        {'nodeId': 'wake', 'choiceKey': 'WAKE_07:00', 'reactionTimeMs': 1},
        {'nodeId': 'd1', 'choiceKey': 'BRUSH_READY', 'reactionTimeMs': 1},
        {'nodeId': 'd2a', 'choiceKey': 'READ_THEN_SLEEP', 'reactionTimeMs': 1},
        {'nodeId': 'd3_awake', 'choiceKey': 'LIE_NO_SCREEN', 'reactionTimeMs': 1},
        {'nodeId': 'd4_normal', 'choiceKey': 'FRESH_BREAKFAST_GO', 'reactionTimeMs': 1},
    ]
    err = validate_choices('sleep-decisions', choices)
    assert err is not None
    assert 'BED_' in err
