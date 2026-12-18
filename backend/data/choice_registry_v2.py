"""Choice → indicator points for storyline-v2.

Each listed point is 0, 1, or 2: none, some, or clear.
Hours slept come from the bedtime and wake clocks in wellbeing_scorer.
Social A–D answers are scored separately.
"""

CONTENT_VERSION = 'storyline-v2'
REGISTRY_VERSION = 'choice-registry-v3'

# assignment-deadline: avoidance, sleep, social. Reaction time is scored separately.
ASSIGNMENT_REGISTRY = {
    'd1': {
        'EARLY': {},
        'PLAN_AHEAD': {'avoidance': 1},
        'ONE_WEEK': {'avoidance': 1, 'sleep': 1},
        'LAST_MINUTE': {'avoidance': 2, 'sleep': 2},
    },
    'd1a': {
        'REVISE_THEN_REPLY': {},
        'NO_REPLY': {'avoidance': 1, 'social': 2},
        'BUSY_REDIRECT': {'social': 1},
    },
    'd1b': {
        'REVISE_THEN_REPLY': {},
        'NO_REPLY': {'avoidance': 1, 'social': 2},
        'BUSY_REDIRECT': {'social': 1},
    },
    'd1c': {
        'ASK_FRIEND': {'avoidance': 2, 'sleep': 1},
        'PANIC': {'avoidance': 1, 'sleep': 1},
        'FOCUS_ONLY': {'avoidance': 1, 'sleep': 2, 'social': 2},
    },
    'd3': {
        'SCROLL_FIRST': {'avoidance': 2, 'sleep': 1},
        'NAP_THEN_WORK': {'avoidance': 1, 'sleep': 1},
        'KEEP_WORKING': {'sleep': 2},
    },
    'd3a': {
        'AI_RUSH': {'avoidance': 2, 'social': 2},
        'RUSH_THEN_MESSAGE': {'avoidance': 1, 'social': 1},
        'UPDATE_THEN_WORK': {},
    },
    'd3b': {
        'SKIM_SECTIONS': {'avoidance': 2},
        'CHECK_THEN_REPLY': {'social': 1},
        'SHORT_REPLY_FOCUS': {'social': 2},
    },
    'd3c': {
        'MESSAGE_ALI': {},
        'DO_HIS_SECTION': {},
        'LEAVE_AND_EXPLAIN': {'social': 2},
    },
}

# sleep-decisions: routine = putting off sleep, recovery = hard to get up.
# sleep_q is hours slept, scored from the two clocks.
SLEEP_REGISTRY = {
    'd1': {
        'BRUSH_READY': {},
        'SCROLL_HOUR': {'routine': 2},
        'START_NIGHT': {'routine': 2},
    },
    'd2a': {
        'READ_THEN_SLEEP': {},
        'PHONE_FIVE_MIN': {'routine': 1},
        'OFFLINE_ALARM_SLEEP': {},
    },
    'd2b': {
        'BINGE_UNTIL_TIRED': {'routine': 2},
        'ONE_MORE_HOUR': {'routine': 1},
        'PUT_PHONE_DOWN': {},
    },
    'd2c': {
        'ALL_NIGHTER': {'routine': 2, 'recovery': 2},
        'THIRTY_MORE': {'routine': 1},
        'SLEEP_NOW': {},
    },
    'd3_awake': {
        'PHONE_UNTIL_SLEEPY': {'routine': 2},
        'LAPTOP_HOMEWORK': {'routine': 2},
        'LIE_NO_SCREEN': {},
    },
    'd3_awake_up': {
        'PHONE_UNTIL_SLEEPY': {'routine': 2},
        'LAPTOP_HOMEWORK': {'routine': 2},
        'LIE_NO_SCREEN': {},
    },
    'd3_woken': {
        'PHONE_UNTIL_SLEEPY': {'routine': 2},
        'LAPTOP_HOMEWORK': {'routine': 2},
        'KEEP_SLEEPING': {},
    },
    'd4_normal': {
        'FRESH_BREAKFAST_GO': {},
        'SNOOZE_TO_730': {'recovery': 1},
        'SLEEP_TO_745_RUN': {'recovery': 2},
    },
    'd4_late': {
        'BRUSH_AND_RUN': {'recovery': 1},
        'BRUSH_SLOW_SIDE_DOOR': {'recovery': 2},
        'ASK_FRIEND_SIGN_IN': {'recovery': 2},
    },
}

CHOICE_REGISTRY = {
    'assignment-deadline': ASSIGNMENT_REGISTRY,
    'sleep-decisions': SLEEP_REGISTRY,
}

# Highest raw total one real play can reach. Dividing by this maps that play to 10.
MAX_RAW = {
    'avoidance': 8.0,
    'sleep': 6.0,
    'social': 4.0,
    'anxiety_rt': 10.0,
    'routine': 6.0,
    'sleep_q': 2.0,
    'recovery': 4.0,
    # social likert (already 0–3 averages, normalised separately)
    'social_frequency': 3.0,
    'perceived_support': 3.0,
    'belonging': 3.0,
    'loneliness': 3.0,
}

SOCIAL_NODE_INDICATOR = {
    'freq_lunch': 'social_frequency',
    'freq_after_class': 'social_frequency',
    'freq_campus': 'social_frequency',
    'support_exams': 'perceived_support',
    'support_personal': 'perceived_support',
    'support_assignment': 'perceived_support',
    'belong_group': 'belonging',
    'belong_club': 'belonging',
    'belong_yourself': 'belonging',
    'lonely_left_out': 'loneliness',
    'lonely_no_one': 'loneliness',
    'lonely_clinic': 'loneliness',
}

LIKERT_SCORE = {'A': 0.0, 'B': 1.0, 'C': 2.0, 'D': 3.0}
