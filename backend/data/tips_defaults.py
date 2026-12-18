"""Evidence-based wellbeing tips — seeded into the database on startup."""

# (title, student text, actions, reference name, reference url)
_BREAK_IT_DOWN = (
    'Break It Down, Start Today',
    'This score is high when the assignment was left until late. Read one page or write one paragraph, and set a time to do only that.',
    (
        'Start with one page or one paragraph.',
        'Work for 25 minutes, then stop.',
    ),
    'Miyake & Kane (2022)',
    'https://journals.sagepub.com/doi/10.1177/09637214211070814',
)

_SLEEP_PRIORITY = (
    'Make Sleep a Priority',
    'This score is high when sleep was cut short for work, bedtime slipped, or getting up was hard. Keep one bedtime and one wake-up time, including weekends.',
    (
        'Stop studying before that bedtime.',
        'Aim for at least 7 hours of sleep.',
    ),
    'CDC — About Sleep; Watson et al. (2015)',
    'https://www.cdc.gov/sleep/about/index.html',
)

_RECONNECT = (
    'Reconnect at Your Own Pace',
    'This score is high when contact with other students was rare. Send one short message to someone you know. A long conversation is not required.',
    (
        'Message one person you already know.',
        'Go to one class or lunch you are already supposed to attend.',
    ),
    'NHS — Feeling lonely; UHI Mental Health Conditions Toolkit',
    'https://www.nhs.uk/mental-health/feelings-symptoms-behaviours/feelings-and-symptoms/feeling-lonely/',
)

_CONNECTIONS = (
    'Build Meaningful Connections',
    'This score is high when you felt left out, or the group did not feel like yours. Stay for one activity with people who share a class or an interest.',
    (
        'Join one club or class chat you already have a reason to enter.',
        'Stay for one meet-up, not a whole semester of events.',
    ),
    'NHS — Every Mind Matters; WHO — Social connection (2025)',
    'https://www.nhs.uk/every-mind-matters/lifes-challenges/loneliness/',
)

_REACH_OUT = (
    'Reach Out and Express Your Needs',
    'This score is high when it felt like no one would help with work or a hard day. Tell one person what would help: advice, a hand with the task, or someone to listen.',
    (
        'Name one person you can ask.',
        'University counselling can help if you need it.',
    ),
    'NHS — How to talk about your mental health; HealthHub MindSG',
    'https://www.nhs.uk/every-mind-matters/mental-wellbeing-tips/how-to-talk-about-your-mental-health/',
)


def _bind(scenario: str, order: int, spec: tuple, indicator: str) -> tuple:
    title, text, actions, ref_name, ref_url = spec
    return (scenario, order, title, text, '\n'.join(actions), ref_name, ref_url, indicator)


# One row per scenario indicator the suggestion is filed under.
# Related scores (hours slept, belonging, and so on) reuse the same text at selection time.
TIPS_SEED = [
    _bind('assignment-deadline', 1, _BREAK_IT_DOWN, 'avoidance'),
    _bind('assignment-deadline', 2, _SLEEP_PRIORITY, 'sleep_sacrifice'),
    _bind('assignment-deadline', 3, _RECONNECT, 'social_withdrawal'),
    _bind('sleep-decisions', 1, _SLEEP_PRIORITY, 'routine'),
    _bind('social-interaction', 1, _RECONNECT, 'social_frequency'),
    _bind('social-interaction', 2, _CONNECTIONS, 'loneliness'),
    _bind('social-interaction', 3, _REACH_OUT, 'perceived_support'),
]

# Sentences from earlier shipments. Startup archives rows that still have this exact text.
PREVIOUS_TIP_TEXT = {
    ('sleep-decisions', 2): 'If your mind races when you lie down, try box breathing: in for 4 counts, hold for 4, out for 4, hold for 4. Repeat 4 times. It activates your parasympathetic system within 90 seconds.',
    ('sleep-decisions', 3): 'Write down the one thing worrying you most — and one small action for tomorrow — before you sleep. Getting it out of your head onto paper reduces nocturnal rumination.',
    ('sleep-decisions', 5): 'If you feel irritable after poor sleep, name the emotion before reacting. Saying "I am irritable because I am sleep-deprived" creates a pause between trigger and response.',
    ('social-interaction', 1): 'When overwhelmed, a brief honest reply is far better than leaving it on read. "I am really stretched right now, can we talk tomorrow?" preserves the relationship.',
    ('social-interaction', 2): 'Social support is the single most replicated stress buffer in psychology research. Accepting a friend reaching out reduces cortisol more effectively than being alone with the same workload.',
    ('social-interaction', 3): 'When you receive an ambiguous message from a lecturer, assume a neutral interpretation first and reply promptly. Unanswered vague messages grow much larger in your mind than they are in reality.',
    ('social-interaction', 4): 'Public criticism is feedback about your work, not a verdict on you as a person. "My discussion section needs restructuring" is a solvable task. "I am a disaster" is not useful.',
    ('social-interaction', 5): 'If group work feels unbalanced, name it early and calmly. A short message now is much easier than a resentful confrontation later.',
}

_LAST_SHIPPED = (
    'Break your work into 25-minute focused blocks. Set a timer and commit to starting — not finishing — the task.',
    'Put your phone face-down or in another room before starting. Social media checks during study increase total completion time by up to 40%.',
    'Sleeping fewer than 6 hours reduces cognitive performance more than being mildly drunk. A 20-minute nap before 3 PM beats an extra coffee.',
    'Studying with a friend — even silently on a video call — reduces avoidance. Peer presence reduces anxiety and keeps you accountable.',
    'The blue light from your phone suppresses melatonin for up to 3 hours. Putting the phone in a drawer is the single most effective sleep hygiene action tonight.',
    'Hours slept is wake time minus bedtime. A night of 7 to 9 hours is the steady band. Under 6 or over 11 is the high score.',
    'If last night was short, do not plan another short night to catch up on work. A second short night raises the same hours-slept score.',
    'Set one alarm only and put your phone across the room. Snoozing fragments sleep and makes you feel worse than simply getting up.',
    'Pushing bedtime back to finish work is putting off sleep, even when the work gets done. Start the wind-down before the task expands.',
    'When a classmate messages you, a short honest reply keeps the contact going. "I am stretched today, can we talk tomorrow?" is enough.',
    'If a friend offers help with the workload, taking that offer is support. Handling every part alone is what this score treats as low support.',
    'A short message that you are still in the group keeps you in the work. Staying silent makes the group feel further away.',
    'If you have been carrying the work alone, one message to a classmate is enough to start. You do not need a long conversation.',
    'If group work feels uneven, say so early in one calm message. A short note now is easier than dropping out of the replies later.',
)

RETIRED_TIP_TEXT = frozenset(_LAST_SHIPPED) | frozenset(PREVIOUS_TIP_TEXT.values())

# Longer evidence-based paragraphs already stored. Startup replaces these exact sentences.
LONG_TIP_TEXT = frozenset({
    'Feeling overwhelmed by an assignment? Try breaking it into smaller, manageable steps. '
    'Set a specific time to complete the first step, such as reading one page or writing a short paragraph. '
    'Focus on making progress rather than completing everything at once. '
    'You can also use a study timer to organise your work and take short breaks.',
    'Avoid regularly sacrificing your sleep to complete academic tasks. '
    'Try establishing a consistent bedtime and wake-up schedule, including on weekends. '
    'Plan your study activities earlier in the day and set a reminder to wind down before bedtime. '
    'Getting sufficient sleep supports your health, emotional wellbeing and daily functioning.',
    'If you have been avoiding social interactions, try taking small steps to reconnect with others. '
    'Start by greeting a classmate, sending a message to a friend or participating in an activity you enjoy. '
    'You do not need to attend every social event. '
    'Choose comfortable opportunities to interact with others at your own pace.',
    'Feeling lonely does not mean you have to face everything alone. '
    'Try joining a student club, attending a group activity or spending time with people who share your interests. '
    'You can also reach out to someone you trust and share how you feel. '
    'Start with small interactions and give yourself time to develop meaningful connections.',
    'Everyone needs support sometimes. Think about people you trust, such as friends, family members, '
    'lecturers or university counsellors. When facing difficulties, try explaining what kind of support you need, '
    'whether it is advice, practical help or simply someone to listen. '
    'Remember that asking for help is a positive step towards taking care of yourself.',
    'Break the assignment into one small first step, such as reading a page or writing a paragraph, and set a time to do only that.',
    'Keep a regular bedtime and wake-up time, including weekends, and avoid trading sleep for study.',
    'Take one small step, such as greeting a classmate or messaging a friend. You do not have to join every social event.',
    'Join a club or spend time with people who share an interest, and tell one person you trust how you feel.',
    'Tell someone you trust what would help, whether that is advice, practical help, or someone to listen.',
})

VALID_SCENARIOS = ('assignment-deadline', 'sleep-decisions', 'social-interaction')
