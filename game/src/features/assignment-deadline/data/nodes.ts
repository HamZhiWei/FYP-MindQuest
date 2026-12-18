export type RiskLevel = 'low' | 'mid' | 'high';

export interface ChoiceOption {
  key: string;
  label: string;
  next: string;
  riskLevel: RiskLevel;
}

export interface TimelineOption {
  key: string;
  label: string;
  week: number;
  next: string;
  riskLevel: RiskLevel;
}

export type StageNode =
  | {
      id: string;
      kind: 'choice';
      title: string;
      situation: string;
      image?: string;
      choices: ChoiceOption[];
    }
  | {
      id: string;
      kind: 'timeline';
      title: string;
      situation: string;
      options: TimelineOption[];
    }
  | {
      id: string;
      kind: 'end';
    };

export const ASSIGNMENT_START_NODE = 'd1';

export const ASSIGNMENT_NODES: Record<string, StageNode> = {
  d1: {
    id: 'd1',
    kind: 'timeline',
    title: 'Assignment Deadline',
    situation:
      'There is an individual assignment due in Week 6. It is currently Week 3. You need to decide how to approach it.',
    options: [
      {
        key: 'EARLY',
        label: 'Finish early and free up later weeks',
        week: 3,
        next: 'd1a',
        riskLevel: 'low',
      },
      {
        key: 'PLAN_AHEAD',
        label: 'Start mid-way with steady progress',
        week: 4,
        next: 'd1b',
        riskLevel: 'mid',
      },
      {
        key: 'ONE_WEEK',
        label: 'Leave about one week to finish',
        week: 5,
        next: 'd1b',
        riskLevel: 'mid',
      },
      {
        key: 'LAST_MINUTE',
        label: 'Start near the deadline',
        week: 6,
        next: 'd1c',
        riskLevel: 'high',
      },
    ],
  },

  d1a: {
    id: 'd1a',
    kind: 'choice',
    title: 'Assignment Deadline',
    situation:
      'Your individual assignment is already done, so you have more time to revise. Ali messages you asking for your answers.',
    image: '/images/assignment-deadline/d1a.png',
    choices: [
      {
        key: 'REVISE_THEN_REPLY',
        label: 'Finish revising all the topics first, then reply to him at night.',
        next: 'd3',
        riskLevel: 'low',
      },
      {
        key: 'NO_REPLY',
        label: 'Do not reply.',
        next: 'd3',
        riskLevel: 'mid',
      },
      {
        key: 'BUSY_REDIRECT',
        label: 'Reply that you are busy and tell him to ask someone else.',
        next: 'd3',
        riskLevel: 'low',
      },
    ],
  },

  d1b: {
    id: 'd1b',
    kind: 'choice',
    title: 'Assignment Deadline',
    situation:
      'Your individual assignment is almost done, so you still have some time to revise. Ali messages you asking for your answers.',
    image: '/images/assignment-deadline/d1b.png',
    choices: [
      {
        key: 'REVISE_THEN_REPLY',
        label: 'Finish revising all the topics first, then reply to him at night.',
        next: 'd3',
        riskLevel: 'low',
      },
      {
        key: 'NO_REPLY',
        label: 'Do not reply.',
        next: 'd3',
        riskLevel: 'mid',
      },
      {
        key: 'BUSY_REDIRECT',
        label: 'Reply that you are busy and tell him to ask someone else.',
        next: 'd3',
        riskLevel: 'low',
      },
    ],
  },

  d1c: {
    id: 'd1c',
    kind: 'choice',
    title: 'Assignment Deadline',
    situation:
      'The individual assignment is due soon, and you are only starting now. The Week 6 quiz is also coming up.',
    image: '/images/assignment-deadline/d1c.png',
    choices: [
      {
        key: 'ASK_FRIEND',
        label:
          'Ask a friend for their assignment and exam notes so you can still finish in time.',
        next: 'd3',
        riskLevel: 'high',
      },
      {
        key: 'PANIC',
        label:
          'You feel intense pressure, worry you will not finish, and regret waiting.',
        next: 'd3',
        riskLevel: 'high',
      },
      {
        key: 'FOCUS_ONLY',
        label:
          'Turn down all social plans and entertainment and focus only on finishing.',
        next: 'd3',
        riskLevel: 'mid',
      },
    ],
  },

  d3: {
    id: 'd3',
    kind: 'choice',
    title: 'Assignment Deadline',
    situation:
      'It is Week 13. The group assignment report is not finished. Submission closes in 8 hours. You feel tired.',
    image: '/images/assignment-deadline/d3.png',
    choices: [
      {
        key: 'SCROLL_FIRST',
        label: 'Scroll on your phone first; start when you feel ready.',
        next: 'd3a',
        riskLevel: 'high',
      },
      {
        key: 'NAP_THEN_WORK',
        label: 'Take a 30-minute nap, then continue.',
        next: 'd3b',
        riskLevel: 'mid',
      },
      {
        key: 'KEEP_WORKING',
        label: 'Keep working until it is done.',
        next: 'd3c',
        riskLevel: 'low',
      },
    ],
  },

  d3a: {
    id: 'd3a',
    kind: 'choice',
    title: 'Assignment Deadline',
    situation:
      'The group leader asks for progress in the chat and tags you. You were watching reels and did not notice how much time had passed. Your part is still incomplete.',
    image: '/images/assignment-deadline/d3a.png',
    choices: [
      {
        key: 'AI_RUSH',
        label:
          'Drop it into AI, submit a rough version, and finish in under 15 minutes.',
        next: 'end',
        riskLevel: 'high',
      },
      {
        key: 'RUSH_THEN_MESSAGE',
        label:
          'Work in a rush, regretting the delay, and only message the leader once it is done.',
        next: 'end',
        riskLevel: 'mid',
      },
      {
        key: 'UPDATE_THEN_WORK',
        label: 'Update the leader on your progress first, then continue working.',
        next: 'end',
        riskLevel: 'low',
      },
    ],
  },

  d3b: {
    id: 'd3b',
    kind: 'choice',
    title: 'Assignment Deadline',
    situation:
      "After the nap you work more efficiently. The leader asks everyone to check each other's sections. A close friend messages you to chat.",
    image: '/images/assignment-deadline/d3b.png',
    choices: [
      {
        key: 'SKIM_SECTIONS',
        label: "Look through the other sections quickly and leave any problems for the leader.",
        next: 'end',
        riskLevel: 'high',
      },
      {
        key: 'CHECK_THEN_REPLY',
        label: 'Finish checking the report carefully, then reply to your friend.',
        next: 'end',
        riskLevel: 'low',
      },
      {
        key: 'SHORT_REPLY_FOCUS',
        label: 'Send your friend a short reply to end the chat, then check the report.',
        next: 'end',
        riskLevel: 'mid',
      },
    ],
  },

  d3c: {
    id: 'd3c',
    kind: 'choice',
    title: 'Assignment Deadline',
    situation:
      "You finished your own section early. Ali's section is still empty, and there has been no progress update.",
    choices: [
      {
        key: 'MESSAGE_ALI',
        label: 'Feel anxious and private-message Ali to ask about his progress.',
        next: 'end',
        riskLevel: 'mid',
      },
      {
        key: 'DO_HIS_SECTION',
        label: 'Complete his section yourself, then submit.',
        next: 'end',
        riskLevel: 'mid',
      },
      {
        key: 'LEAVE_AND_EXPLAIN',
        label:
          'Decide it is not your responsibility; leave his part unfinished, submit, and explain to the lecturer.',
        next: 'end',
        riskLevel: 'high',
      },
    ],
  },

  end: {
    id: 'end',
    kind: 'end',
  },
};

export function getAssignmentNode(id: string): StageNode {
  const node = ASSIGNMENT_NODES[id];
  if (!node) throw new Error(`Unknown assignment node: ${id}`);
  return node;
}
