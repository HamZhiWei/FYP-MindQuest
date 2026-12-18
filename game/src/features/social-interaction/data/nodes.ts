export type RiskLevel = 'low' | 'mid' | 'high';

export type SocialIndicator =
  | 'social_frequency'
  | 'perceived_support'
  | 'belonging'
  | 'loneliness';

export interface DialogueLine {
  speaker: 'A' | 'B';
  text: string;
}

export interface ChoiceOption {
  key: string;
  label: string;
  next: string;
  riskLevel: RiskLevel;
}

export type StageNode =
  | {
      id: string;
      kind: 'dialogue';
      title: string;
      indicator: SocialIndicator;
      indicatorLabel: string;
      sceneLabel: string;
      dialogue: DialogueLine[];
      question: string;
      choices: ChoiceOption[];
    }
  | {
      id: string;
      kind: 'end';
    };

export const SOCIAL_START_NODE = 'freq_lunch';
export const SOCIAL_TITLE = 'Social Interaction';

const FREQ_SCALE = [
  { key: 'A', label: 'Almost every day', riskLevel: 'low' as const },
  { key: 'B', label: 'Several times a week', riskLevel: 'mid' as const },
  { key: 'C', label: 'About once a week', riskLevel: 'mid' as const },
  { key: 'D', label: 'Rarely or never', riskLevel: 'high' as const },
];

const ACTIVITY_SCALE = [
  { key: 'A', label: 'Very often', riskLevel: 'low' as const },
  { key: 'B', label: 'Often', riskLevel: 'mid' as const },
  { key: 'C', label: 'Sometimes', riskLevel: 'mid' as const },
  { key: 'D', label: 'Rarely or never', riskLevel: 'high' as const },
];

const CONFIDENCE_SCALE = [
  { key: 'A', label: 'Very confident', riskLevel: 'low' as const },
  { key: 'B', label: 'Confident', riskLevel: 'mid' as const },
  { key: 'C', label: 'Less confident', riskLevel: 'mid' as const },
  { key: 'D', label: 'Not confident at all', riskLevel: 'high' as const },
];

const RELY_SCALE = [
  { key: 'A', label: 'A great deal', riskLevel: 'low' as const },
  { key: 'B', label: 'Quite a lot', riskLevel: 'mid' as const },
  { key: 'C', label: 'A little', riskLevel: 'mid' as const },
  { key: 'D', label: 'Not at all', riskLevel: 'high' as const },
];

const LIKELY_SCALE = [
  { key: 'A', label: 'Very likely', riskLevel: 'low' as const },
  { key: 'B', label: 'Likely', riskLevel: 'mid' as const },
  { key: 'C', label: 'Slightly likely', riskLevel: 'mid' as const },
  { key: 'D', label: 'Very unlikely', riskLevel: 'high' as const },
];

const VALUED_SCALE = [
  { key: 'A', label: 'Almost always', riskLevel: 'low' as const },
  { key: 'B', label: 'Often', riskLevel: 'mid' as const },
  { key: 'C', label: 'Sometimes', riskLevel: 'mid' as const },
  { key: 'D', label: 'Rarely or never', riskLevel: 'high' as const },
];

const BELONG_SCALE = [
  { key: 'A', label: 'Very strongly', riskLevel: 'low' as const },
  { key: 'B', label: 'Strongly', riskLevel: 'mid' as const },
  { key: 'C', label: 'Slightly', riskLevel: 'mid' as const },
  { key: 'D', label: 'Not at all', riskLevel: 'high' as const },
];

/** Loneliness: higher frequency of lonely feelings = higher risk */
const LONELY_SCALE = [
  { key: 'A', label: 'Never', riskLevel: 'low' as const },
  { key: 'B', label: 'Rarely', riskLevel: 'mid' as const },
  { key: 'C', label: 'Sometimes', riskLevel: 'mid' as const },
  { key: 'D', label: 'Often', riskLevel: 'high' as const },
];

function withNext(
  scale: { key: string; label: string; riskLevel: RiskLevel }[],
  next: string,
): ChoiceOption[] {
  return scale.map((item) => ({ ...item, next }));
}

export const SOCIAL_NODES: Record<string, StageNode> = {
  freq_lunch: {
    id: 'freq_lunch',
    kind: 'dialogue',
    title: SOCIAL_TITLE,
    indicator: 'social_frequency',
    indicatorLabel: 'Social Interaction Frequency',
    sceneLabel: 'Lunchtime with Classmates - 1/3',
    dialogue: [
      { speaker: 'A', text: 'Hey! Do you usually have lunch with your classmates?' },
      {
        speaker: 'B',
        text: 'Sometimes! I eat with them when we have classes together, but on other days, I usually eat alone.',
      },
      {
        speaker: 'A',
        text: 'I see! How often do you spend time with your friends during lunch?',
      },
    ],
    question:
      'How often do you usually have lunch or spend time with your friends or classmates?',
    choices: withNext(FREQ_SCALE, 'freq_after_class'),
  },

  freq_after_class: {
    id: 'freq_after_class',
    kind: 'dialogue',
    title: SOCIAL_TITLE,
    indicator: 'social_frequency',
    indicatorLabel: 'Social Interaction Frequency',
    sceneLabel: 'After-Class Conversations - 2/3',
    dialogue: [
      {
        speaker: 'A',
        text: 'Hey, how was your class today? I talked to a few classmates after class. What about you?',
      },
      {
        speaker: 'B',
        text: "I usually head straight home after class. I don't really talk to people unless I need to.",
      },
    ],
    question:
      'How often do you have casual conversations with your friends or classmates outside of class activities?',
    choices: withNext(FREQ_SCALE, 'freq_campus'),
  },

  freq_campus: {
    id: 'freq_campus',
    kind: 'dialogue',
    title: SOCIAL_TITLE,
    indicator: 'social_frequency',
    indicatorLabel: 'Social Interaction Frequency',
    sceneLabel: 'Campus Activities - 3/3',
    dialogue: [
      {
        speaker: 'A',
        text: 'Hey! Our faculty is organizing a campus event this weekend. Are you joining?',
      },
      {
        speaker: 'B',
        text: "I'm not sure yet. I don't usually join these kinds of activities.",
      },
      {
        speaker: 'A',
        text: 'Really? I enjoy meeting people and spending time with friends at events.',
      },
    ],
    question:
      'How often do you participate in social activities with other students, such as club events, group outings, or campus gatherings?',
    choices: withNext(ACTIVITY_SCALE, 'support_exams'),
  },

  support_exams: {
    id: 'support_exams',
    kind: 'dialogue',
    title: SOCIAL_TITLE,
    indicator: 'perceived_support',
    indicatorLabel: 'Perceived Social Support',
    sceneLabel: 'Stress Before Exams - 1/3',
    dialogue: [
      { speaker: 'A', text: 'Hey, you seem worried today. Is everything okay?' },
      {
        speaker: 'B',
        text: "I'm really stressed about the upcoming exams. I'm afraid I won't do well.",
      },
      {
        speaker: 'A',
        text: 'Have you talked to anyone about how you\'re feeling?',
      },
      {
        speaker: 'B',
        text: "Not yet. I'm not sure if anyone would understand.",
      },
    ],
    question:
      'When you feel stressed about your studies, how confident are you that someone is available to listen to you?',
    choices: withNext(CONFIDENCE_SCALE, 'support_personal'),
  },

  support_personal: {
    id: 'support_personal',
    kind: 'dialogue',
    title: SOCIAL_TITLE,
    indicator: 'perceived_support',
    indicatorLabel: 'Perceived Social Support',
    sceneLabel: 'Facing a Personal Problem - 2/3',
    dialogue: [
      {
        speaker: 'A',
        text: 'You seem a little quiet lately. Is something bothering you?',
      },
      {
        speaker: 'B',
        text: "I've been dealing with a personal problem, but I don't know what to do.",
      },
      {
        speaker: 'A',
        text: 'Is there someone you could talk to about it?',
      },
      {
        speaker: 'B',
        text: "I have a few people in mind, but I'm not sure whether they would be willing to help.",
      },
    ],
    question:
      'If you faced a personal problem, how much could you rely on someone close to you for support?',
    choices: withNext(RELY_SCALE, 'support_assignment'),
  },

  support_assignment: {
    id: 'support_assignment',
    kind: 'dialogue',
    title: SOCIAL_TITLE,
    indicator: 'perceived_support',
    indicatorLabel: 'Perceived Social Support',
    sceneLabel: 'Needing Help with University Work - 3/3',
    dialogue: [
      {
        speaker: 'A',
        text: 'Hey, have you started working on the group assignment?',
      },
      {
        speaker: 'B',
        text: "I've started, but I'm struggling with some parts. I don't want to bother anyone by asking for help.",
      },
      {
        speaker: 'A',
        text: "I usually ask my classmates when I get stuck. They're often willing to help.",
      },
    ],
    question:
      'If you needed help with an assignment, how likely is it that a friend or classmate would help you?',
    choices: withNext(LIKELY_SCALE, 'belong_group'),
  },

  belong_group: {
    id: 'belong_group',
    kind: 'dialogue',
    title: SOCIAL_TITLE,
    indicator: 'belonging',
    indicatorLabel: 'Sense of Belonging',
    sceneLabel: 'Working on a Group Assignment - 1/3',
    dialogue: [
      { speaker: 'A', text: "How's your group assignment going?" },
      {
        speaker: 'B',
        text: "It's going okay, but sometimes I feel like my ideas aren't really considered by the others.",
      },
      {
        speaker: 'A',
        text: "That's tough. Everyone should have a chance to contribute.",
      },
    ],
    question:
      'How often do you feel that your opinions and ideas are valued by your classmates during group activities?',
    choices: withNext(VALUED_SCALE, 'belong_club'),
  },

  belong_club: {
    id: 'belong_club',
    kind: 'dialogue',
    title: SOCIAL_TITLE,
    indicator: 'belonging',
    indicatorLabel: 'Sense of Belonging',
    sceneLabel: 'Participating in a Campus Club - 2/3',
    dialogue: [
      {
        speaker: 'A',
        text: 'Hey! Are you enjoying the activities in your university club?',
      },
      {
        speaker: 'B',
        text: "I'm still getting used to it. Everyone seems to have their own group of friends, so I sometimes feel like an outsider.",
      },
      {
        speaker: 'A',
        text: 'It can take time to get comfortable. I hope you find your place here!',
      },
    ],
    question:
      'How strongly do you feel that you belong to a group or community at your university?',
    choices: withNext(BELONG_SCALE, 'belong_yourself'),
  },

  belong_yourself: {
    id: 'belong_yourself',
    kind: 'dialogue',
    title: SOCIAL_TITLE,
    indicator: 'belonging',
    indicatorLabel: 'Sense of Belonging',
    sceneLabel: 'Being Yourself Around Friends - 3/3',
    dialogue: [
      {
        speaker: 'A',
        text: 'You seem really comfortable around your friends. Do you feel like you can be yourself with them?',
      },
      {
        speaker: 'B',
        text: "Yes! I don't have to pretend to be someone else, and I feel accepted even when we have different opinions.",
      },
      {
        speaker: 'A',
        text: "That's great! It's nice to have people who accept you for who you are.",
      },
    ],
    question:
      'How often do you feel accepted for who you are when you spend time with your friends or classmates?',
    choices: withNext(VALUED_SCALE, 'lonely_left_out'),
  },

  lonely_left_out: {
    id: 'lonely_left_out',
    kind: 'dialogue',
    title: SOCIAL_TITLE,
    indicator: 'loneliness',
    indicatorLabel: 'Loneliness',
    sceneLabel: 'Feeling Left Out - 1/3',
    dialogue: [
      {
        speaker: 'A',
        text: "Hey, did you see the photos from yesterday's gathering? Everyone seemed to have a great time!",
      },
      {
        speaker: 'B',
        text: "Yes, I saw them. I wasn't invited, so I felt a little left out.",
      },
      {
        speaker: 'A',
        text: 'That must have been disappointing. Have you felt that way before?',
      },
      {
        speaker: 'B',
        text: "Sometimes. It feels like everyone has their own group, and I'm not really part of one.",
      },
    ],
    question:
      'How often do you feel left out when your friends or classmates spend time together?',
    choices: withNext(LONELY_SCALE, 'lonely_no_one'),
  },

  lonely_no_one: {
    id: 'lonely_no_one',
    kind: 'dialogue',
    title: SOCIAL_TITLE,
    indicator: 'loneliness',
    indicatorLabel: 'Loneliness',
    sceneLabel: 'Having No One to Talk To - 2/3',
    dialogue: [
      { speaker: 'A', text: 'Hey, how was your day?' },
      {
        speaker: 'B',
        text: "It was okay, I guess. A lot happened today, but I don't really have anyone to share it with.",
      },
      {
        speaker: 'A',
        text: "Don't you usually talk to your friends about your day?",
      },
      {
        speaker: 'B',
        text: "Not really. We talk sometimes, but I don't feel like I have someone I can really connect with.",
      },
    ],
    question:
      'How often do you feel that you lack someone with whom you can share your thoughts or experiences?',
    choices: withNext(LONELY_SCALE, 'lonely_clinic'),
  },

  lonely_clinic: {
    id: 'lonely_clinic',
    kind: 'dialogue',
    title: SOCIAL_TITLE,
    indicator: 'loneliness',
    indicatorLabel: 'Loneliness',
    sceneLabel: 'Going to the Clinic Alone - 3/3',
    dialogue: [
      {
        speaker: 'A',
        text: 'Are you here by yourself today? Is there no one accompanying you?',
      },
      {
        speaker: 'B',
        text: "Yes, I came alone. I wasn't sure if my friends were available, so I didn't want to trouble them.",
      },
      {
        speaker: 'A',
        text: 'I see. Do you feel lonely coming here by yourself?',
      },
      {
        speaker: 'B',
        text: "Sometimes, yes. I wish I had someone to accompany me, especially when I'm not feeling well.",
      },
    ],
    question:
      'When you are unwell and need to visit a clinic, how often do you feel lonely because you have no one to accompany you?',
    choices: withNext(LONELY_SCALE, 'end'),
  },

  end: {
    id: 'end',
    kind: 'end',
  },
};

export function getSocialNode(id: string): StageNode {
  const node = SOCIAL_NODES[id];
  if (!node) throw new Error(`Unknown social node: ${id}`);
  return node;
}
