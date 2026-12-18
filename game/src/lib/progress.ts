import type { Choice, ProfileData } from '@/types';

export const PROFILE_KEY = 'profileData';
export const CONSENT_KEY = 'consentAgreed';
export const PSS_PROGRESS_KEY = 'pss10Progress';

const PROFILE_FIELDS = ['gender', 'educationCategory', 'faculty', 'yearOfStudy'] as const;

export interface ScenarioProgress {
  nodeId: string;
  choices: Choice[];
  startedAt: string;
  completed: boolean;
}

function asChoices(value: unknown): Choice[] | null {
  if (!Array.isArray(value)) return null;
  const choices: Choice[] = [];
  for (const item of value) {
    if (!item || typeof item !== 'object') return null;
    const row = item as Partial<Choice>;
    if (typeof row.nodeId !== 'string' || typeof row.choiceKey !== 'string') return null;
    choices.push({
      nodeId: row.nodeId,
      choiceKey: row.choiceKey,
      reactionTimeMs: typeof row.reactionTimeMs === 'number' ? row.reactionTimeMs : 0,
    });
  }
  return choices;
}

export function readScenarioProgress(
  raw: string | null,
  startNodeId: string,
  nodeExists: (id: string) => boolean,
  now: string,
): ScenarioProgress {
  const fresh = (): ScenarioProgress => ({
    nodeId: startNodeId,
    choices: [],
    startedAt: now,
    completed: false,
  });
  if (!raw) return fresh();
  try {
    const saved = JSON.parse(raw) as {
      completed?: unknown;
      nodeId?: unknown;
      choices?: unknown;
      startedAt?: unknown;
    };
    const startedAt = typeof saved.startedAt === 'string' ? saved.startedAt : now;
    const choices = asChoices(saved.choices);
    if (saved.completed === true) {
      return {
        nodeId: nodeExists('end') ? 'end' : startNodeId,
        choices: choices ?? [],
        startedAt,
        completed: true,
      };
    }
    if (!choices?.length || typeof saved.nodeId !== 'string' || !nodeExists(saved.nodeId)) return fresh();
    return { nodeId: saved.nodeId, choices, startedAt, completed: false };
  } catch {
    return fresh();
  }
}

export function readConsent(): boolean {
  return sessionStorage.getItem(CONSENT_KEY) === 'yes';
}

export function writeConsent(agreed: boolean): void {
  if (agreed) sessionStorage.setItem(CONSENT_KEY, 'yes');
  else sessionStorage.removeItem(CONSENT_KEY);
}

export function profileIsComplete(data: ProfileData): boolean {
  if (!(data.gender ?? '').trim() || !(data.educationCategory ?? '').trim()) return false;
  if (data.educationCategory === 'PASUM') return (data.faculty ?? '').trim() !== '';
  if (data.educationCategory !== 'Undergraduate') return true;
  return (data.faculty ?? '').trim() !== '' && (data.yearOfStudy ?? '').trim() !== '';
}

export function playGate(): '/consent' | '/profile' | null {
  if (!readConsent()) return '/consent';
  if (!profileIsComplete(readProfile(sessionStorage.getItem(PROFILE_KEY)))) return '/profile';
  return null;
}

export function readProfile(raw: string | null): ProfileData {
  if (!raw) return {};
  try {
    const data = JSON.parse(raw) as Record<string, unknown>;
    if (!data || typeof data !== 'object' || Array.isArray(data)) return {};
    const profile: ProfileData = {};
    for (const field of PROFILE_FIELDS) {
      if (typeof data[field] === 'string') profile[field] = data[field];
    }
    return profile;
  } catch {
    return {};
  }
}

export function readPssProgress(
  raw: string | null,
  length: number,
): { current: number; answers: (number | null)[] } {
  const blank = () => ({
    current: 0,
    answers: Array.from({ length }, () => null as number | null),
  });
  if (!raw) return blank();
  try {
    const saved = JSON.parse(raw) as { current?: unknown; answers?: unknown };
    if (!Array.isArray(saved.answers) || saved.answers.length !== length) return blank();
    const current =
      typeof saved.current === 'number' && saved.current >= 0 && saved.current < length
        ? Math.floor(saved.current)
        : 0;
    return {
      current,
      answers: saved.answers.map((value) => (typeof value === 'number' ? value : null)),
    };
  } catch {
    return blank();
  }
}

export function selfCheckProgress(): void {
  const nodes = new Set(['start', 'd2', 'end']);
  const exists = (id: string) => nodes.has(id);
  const empty = readScenarioProgress(null, 'start', exists, 't0');
  if (empty.nodeId !== 'start' || empty.choices.length !== 0) throw new Error('empty progress');
  const mid = readScenarioProgress(
    JSON.stringify({
      nodeId: 'd2',
      startedAt: 't1',
      choices: [{ nodeId: 'd1', choiceKey: 'A', reactionTimeMs: 10 }],
    }),
    'start',
    exists,
    't0',
  );
  if (mid.nodeId !== 'd2' || mid.choices.length !== 1 || mid.startedAt !== 't1') {
    throw new Error('in-progress choices were dropped');
  }
  const done = readScenarioProgress(
    JSON.stringify({ completed: true, startedAt: 't1', choices: mid.choices }),
    'start',
    exists,
    't0',
  );
  if (!done.completed || done.nodeId !== 'end') throw new Error('finished scenario did not stay finished');
  const broken = readScenarioProgress('{', 'start', exists, 't0');
  if (broken.nodeId !== 'start') throw new Error('bad save should restart');
  const profile = readProfile(JSON.stringify({ gender: 'Female', faculty: 'CS', extra: 1 }));
  if (profile.gender !== 'Female' || profile.faculty !== 'CS' || 'extra' in profile) {
    throw new Error('profile restore');
  }
  const pss = readPssProgress(JSON.stringify({ current: 4, answers: [1, 2, 3, null, null] }), 5);
  if (pss.current !== 4 || pss.answers[1] !== 2) throw new Error('survey restore');
  if (readPssProgress(JSON.stringify({ current: 1, answers: [1] }), 5).current !== 0) {
    throw new Error('short survey save should restart');
  }
  const undergrad = { gender: 'Female', educationCategory: 'Undergraduate', faculty: 'CS', yearOfStudy: 'Year 1' };
  if (!profileIsComplete(undergrad)) throw new Error('complete profile was rejected');
  if (profileIsComplete({ ...undergrad, yearOfStudy: '' })) throw new Error('undergraduate without a year passed');
  if (profileIsComplete({ ...undergrad, faculty: '' })) throw new Error('undergraduate without a faculty passed');
  if (profileIsComplete({ gender: 'Female', educationCategory: 'PASUM' })) {
    throw new Error('PASUM without a programme passed');
  }
  if (!profileIsComplete({ gender: 'Female', educationCategory: 'PASUM', faculty: 'Foundation in Life Sciences' })) {
    throw new Error('PASUM profile was rejected');
  }
  if (!profileIsComplete({ gender: 'Female', educationCategory: 'Diploma' })) {
    throw new Error('diploma profile was rejected');
  }
}

if (import.meta.env?.DEV) selfCheckProgress();
