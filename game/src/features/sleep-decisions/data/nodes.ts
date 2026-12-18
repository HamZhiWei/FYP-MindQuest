import type { Choice } from '@/types';

export type RiskLevel = 'low' | 'mid' | 'high';

export interface ChoiceOption {
  key: string;
  label: string;
  /** Static next id, or `@d3` / `@d4` for history-based routing */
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
      kind: 'clock';
      title: string;
      situation: string;
      /** Prefix for logged choiceKey, e.g. BED_22:30 or WAKE_07:00 */
      keyPrefix: 'BED' | 'WAKE';
      next: string;
      initialTime: string;
    }
  | {
      id: string;
      kind: 'end';
    };

export const SLEEP_START_NODE = 'bedtime';
export const SLEEP_TITLE = 'Sleep Decision';

export const SLEEP_NODES: Record<string, StageNode> = {
  bedtime: {
    id: 'bedtime',
    kind: 'clock',
    title: SLEEP_TITLE,
    situation: 'Please select your average bedtime in this past month.',
    keyPrefix: 'BED',
    next: 'wake',
    initialTime: '22:00',
  },

  wake: {
    id: 'wake',
    kind: 'clock',
    title: SLEEP_TITLE,
    situation: 'Please select your average wake up time in this past month.',
    keyPrefix: 'WAKE',
    next: 'd1',
    initialTime: '07:00',
  },

  d1: {
    id: 'd1',
    kind: 'choice',
    title: SLEEP_TITLE,
    situation:
      'It is 10:00 PM. You have an 8:00 AM lecture tomorrow. You feel a bit tired.',
    image: '/images/sleep-decision/d1.png',
    choices: [
      {
        key: 'BRUSH_READY',
        label: 'Brush your teeth, wash your face and get ready for bed.',
        next: 'd2a',
        riskLevel: 'low',
      },
      {
        key: 'SCROLL_HOUR',
        label: 'Scroll on your phone for about an hour, then sleep.',
        next: 'd2b',
        riskLevel: 'high',
      },
      {
        key: 'START_NIGHT',
        label: 'Your own night is only starting. You prepare to stay up late.',
        next: 'd2c',
        riskLevel: 'high',
      },
    ],
  },

  d2a: {
    id: 'd2a',
    kind: 'choice',
    title: SLEEP_TITLE,
    situation:
      'You have brushed your teeth and washed your face. What do you do next?',
    image: '/images/sleep-decision/d2a.png',
    choices: [
      {
        key: 'READ_THEN_SLEEP',
        label: 'Pick up a book and read a little; sleep when you feel tired.',
        next: '@d3',
        riskLevel: 'low',
      },
      {
        key: 'PHONE_FIVE_MIN',
        label: 'Pick up your phone for five minutes, then sleep.',
        next: '@d3',
        riskLevel: 'mid',
      },
      {
        key: 'OFFLINE_ALARM_SLEEP',
        label:
          'Pick up your phone only to turn off mobile data, set an alarm, then sleep.',
        next: '@d3',
        riskLevel: 'low',
      },
    ],
  },

  d2b: {
    id: 'd2b',
    kind: 'choice',
    title: SLEEP_TITLE,
    situation:
      'An hour has passed. The novel, comic, drama or anime you just started is still unfinished.',
    image: '/images/sleep-decision/d2b.png',
    choices: [
      {
        key: 'BINGE_UNTIL_TIRED',
        label: 'It is not enough. Keep watching until you are very tired, then sleep.',
        next: '@d3',
        riskLevel: 'high',
      },
      {
        key: 'ONE_MORE_HOUR',
        label: 'Watch for one more hour, then go to sleep.',
        next: '@d3',
        riskLevel: 'high',
      },
      {
        key: 'PUT_PHONE_DOWN',
        label: 'Put the phone down and go to sleep.',
        next: '@d3',
        riskLevel: 'low',
      },
    ],
  },

  d2c: {
    id: 'd2c',
    kind: 'choice',
    title: SLEEP_TITLE,
    situation:
      'It is 4:00 AM. You are very tired, but you still want to keep playing or scrolling.',
    image: '/images/sleep-decision/d2c.png',
    choices: [
      {
        key: 'ALL_NIGHTER',
        label: 'Skip sleep. Stay up through the 8:00 AM class and rest afterwards.',
        next: '@d3',
        riskLevel: 'high',
      },
      {
        key: 'THIRTY_MORE',
        label: 'Thirty more minutes, then sleep.',
        next: '@d3',
        riskLevel: 'high',
      },
      {
        key: 'SLEEP_NOW',
        label: 'Go to sleep right away.',
        next: '@d3',
        riskLevel: 'mid',
      },
    ],
  },

  d3_awake: {
    id: 'd3_awake',
    kind: 'choice',
    title: SLEEP_TITLE,
    situation:
      'You have been lying down for about 30 minutes and cannot sleep. Outside, a thunderstorm starts. The thunder is loud.',
    image: '/images/sleep-decision/d3_awake.png',
    choices: [
      {
        key: 'PHONE_UNTIL_SLEEPY',
        label: 'Pick up your phone to pass the time until you feel sleepy.',
        next: '@d4',
        riskLevel: 'high',
      },
      {
        key: 'LAPTOP_HOMEWORK',
        label: 'Get up, open your laptop, and work on unfinished coursework.',
        next: '@d4',
        riskLevel: 'high',
      },
      {
        key: 'LIE_NO_SCREEN',
        label: 'Stay in bed without picking up a screen.',
        next: '@d4',
        riskLevel: 'low',
      },
    ],
  },

  d3_awake_up: {
    id: 'd3_awake_up',
    kind: 'choice',
    title: SLEEP_TITLE,
    situation:
      'You are still up when a thunderstorm starts. The thunder is loud.',
    image: '/images/sleep-decision/d3_awake_up.png',
    choices: [
      {
        key: 'PHONE_UNTIL_SLEEPY',
        label: 'Pick up your phone to pass the time until you feel sleepy.',
        next: '@d4',
        riskLevel: 'high',
      },
      {
        key: 'LAPTOP_HOMEWORK',
        label: 'Get up, open your laptop, and work on unfinished coursework.',
        next: '@d4',
        riskLevel: 'high',
      },
      {
        key: 'LIE_NO_SCREEN',
        label: 'Stay in bed without picking up a screen.',
        next: '@d4',
        riskLevel: 'low',
      },
    ],
  },

  d3_woken: {
    id: 'd3_woken',
    kind: 'choice',
    title: SLEEP_TITLE,
    situation:
      'You have been asleep for about 30 minutes when a thunderstorm starts. Loud thunder wakes you.',
    image: '/images/sleep-decision/d3_woken.png',
    choices: [
      {
        key: 'PHONE_UNTIL_SLEEPY',
        label: 'Pick up your phone to pass the time until you feel sleepy again.',
        next: '@d4',
        riskLevel: 'high',
      },
      {
        key: 'LAPTOP_HOMEWORK',
        label: 'Get up, open your laptop, and work on unfinished coursework.',
        next: '@d4',
        riskLevel: 'high',
      },
      {
        key: 'KEEP_SLEEPING',
        label: 'Stay in bed and try to go back to sleep.',
        next: '@d4',
        riskLevel: 'low',
      },
    ],
  },

  d4_normal: {
    id: 'd4_normal',
    kind: 'choice',
    title: SLEEP_TITLE,
    situation:
      'It is 7:00 AM. Your alarm rings. The lecture hall is about a 15-minute walk from your hostel.',
    image: '/images/sleep-decision/d4_normal.png',
    choices: [
      {
        key: 'FRESH_BREAKFAST_GO',
        label: 'Wash up, change, have a simple breakfast and head to class.',
        next: 'end',
        riskLevel: 'low',
      },
      {
        key: 'SNOOZE_TO_730',
        label:
          'You want more sleep. You only get up at 7:30, brush your teeth, change and go.',
        next: 'end',
        riskLevel: 'mid',
      },
      {
        key: 'SLEEP_TO_745_RUN',
        label: 'Sleep until 7:45, brush your teeth and run to class.',
        next: 'end',
        riskLevel: 'high',
      },
    ],
  },

  d4_late: {
    id: 'd4_late',
    kind: 'choice',
    title: SLEEP_TITLE,
    situation:
      'The alarm has been ringing for a long time. You open your eyes. It is already 7:45 AM. The lecture hall is about a 15-minute walk away.',
    image: '/images/sleep-decision/d4_late.png',
    choices: [
      {
        key: 'BRUSH_AND_RUN',
        label: 'Brush your teeth quickly and run to class.',
        next: 'end',
        riskLevel: 'mid',
      },
      {
        key: 'BRUSH_SLOW_SIDE_DOOR',
        label:
          'Brush your teeth, walk over slowly and enter through a less noticeable door.',
        next: 'end',
        riskLevel: 'mid',
      },
      {
        key: 'ASK_FRIEND_SIGN_IN',
        label: 'Ask a friend to sign in for you and keep sleeping.',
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

export function getSleepNode(id: string): StageNode {
  const node = SLEEP_NODES[id];
  if (!node) throw new Error(`Unknown sleep node: ${id}`);
  return node;
}

/** D3: awake vs woken based on D2 outcome (Sleep Decisions v2 rules). */
export function resolveD3NodeId(choices: Choice[]): string {
  const d2 = [...choices].reverse().find((c) => c.nodeId.startsWith('d2'));
  if (!d2) return 'd3_awake';

  if (d2.choiceKey === 'ALL_NIGHTER') return 'd3_awake_up';

  if (
    d2.choiceKey === 'SLEEP_NOW' ||
    d2.choiceKey === 'THIRTY_MORE' ||
    d2.choiceKey === 'PUT_PHONE_DOWN' ||
    d2.choiceKey === 'BINGE_UNTIL_TIRED' ||
    d2.choiceKey === 'ONE_MORE_HOUR'
  ) {
    return 'd3_woken';
  }

  // D2a paths (READ_THEN_SLEEP / PHONE_FIVE_MIN / OFFLINE_ALARM_SLEEP)
  return 'd3_awake';
}

/** D4: late wake when sleep debt rules trigger. */
export function resolveD4NodeId(choices: Choice[]): string {
  const keys = new Set(choices.map((c) => c.choiceKey));

  if (
    keys.has('ALL_NIGHTER') ||
    keys.has('BINGE_UNTIL_TIRED') ||
    keys.has('ONE_MORE_HOUR') ||
    keys.has('PHONE_UNTIL_SLEEPY') ||
    keys.has('LAPTOP_HOMEWORK')
  ) {
    return 'd4_late';
  }

  return 'd4_normal';
}

export function resolveSleepNext(
  nextToken: string,
  choicesIncludingCurrent: Choice[],
): string {
  if (nextToken === '@d3') return resolveD3NodeId(choicesIncludingCurrent);
  if (nextToken === '@d4') return resolveD4NodeId(choicesIncludingCurrent);
  return nextToken;
}
