import type { Choice, ProfileData, PSS10Answer, ScenarioId } from '@/types';
import { journeyStep } from '@/lib/journey';
import { getPlaythroughId, setPlaythrough } from '@/lib/playthrough';

const CONTENT_VERSION = 'storyline-v2';

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      ...(init?.headers ?? {}),
    },
  });

  const body = (await response.json().catch(() => ({}))) as {
    error?: string;
  } & T;

  if (!response.ok) {
    throw new ApiError(body.error || `Request failed (${response.status})`, response.status);
  }

  return body;
}

export type SuggestionCard = {
  indicator?: string;
  indicatorLabel?: string;
  tipTitle?: string;
  tipText: string;
  tipActions?: string;
  referenceName?: string;
  referenceUrl?: string;
};

export type BehaviourIndicator = { key: string; label: string; score: number };

export type BehaviourGroup = {
  id: string;
  label: string;
  indicators: BehaviourIndicator[];
};

export async function getPersonalizedTips() {
  const playthroughId = getPlaythroughId();
  const anonSessionToken = getAnonToken();
  if (!playthroughId || !anonSessionToken) return null;
  const params = new URLSearchParams({ playthroughId, anonSessionToken });
  return request<{
    tips: string[];
    focusLabels: string[];
    rows?: SuggestionCard[];
    behaviours?: BehaviourGroup[];
  }>(`/api/v1/tips/personalized?${params}`);
}

export async function submitPSS10(answers: PSS10Answer[]) {
  const sessionId = getSessionId();
  const anonSessionToken = getAnonToken();
  const playthroughId = getPlaythroughId();
  return request<{ ok: boolean; totalScore: number; stressBand: string }>('/api/v1/pss10', {
    method: 'POST',
    headers: anonSessionToken ? { 'X-Session-ID': anonSessionToken } : undefined,
    body: JSON.stringify({
      sessionId,
      anonSessionToken,
      playthroughId: playthroughId || undefined,
      responses: answers,
    }),
  });
}

export function getSessionId(): string | null {
  return sessionStorage.getItem('sessionId');
}

export function getAnonToken(): string | null {
  return sessionStorage.getItem('anonSessionToken');
}

export function clearPlayerSession() {
  sessionStorage.removeItem('sessionId');
  sessionStorage.removeItem('anonSessionToken');
}

export async function initSession(profile: ProfileData) {
  const data = await request<{ sessionId: string; anonSessionToken: string }>(
    '/api/v1/sessions/init',
    {
      method: 'POST',
      body: JSON.stringify({ profileData: profile, scenarioId: 'profile' }),
    },
  );
  sessionStorage.setItem('sessionId', data.sessionId);
  sessionStorage.setItem('anonSessionToken', data.anonSessionToken);
  return data;
}

export async function startPlaythrough() {
  const sessionId = getSessionId();
  const anonSessionToken = getAnonToken();
  const data = await request<{
    playthroughId: string;
    anonSessionToken: string;
    firstScenarioId: ScenarioId;
    playthroughOrder: number;
  }>('/api/v1/playthroughs/start', {
    method: 'POST',
    body: JSON.stringify({ sessionId, anonSessionToken }),
  });
  setPlaythrough(data.playthroughId, data.playthroughOrder);
  sessionStorage.setItem('anonSessionToken', data.anonSessionToken);
  return data;
}

export async function submitScenario(input: {
  scenarioId: ScenarioId;
  choices: Choice[];
  startedAt: string;
  completedAt: string;
}) {
  const step = journeyStep(input.scenarioId);
  const playthroughId = getPlaythroughId();
  const sessionId = getSessionId();
  const anonSessionToken = getAnonToken();

  return request<{
    sessionId: string;
    compositeIndex: number;
    riskBand: string;
    scenarioIndicators: Record<string, number>;
    nextScenarioId: string | null;
    journeyComplete: boolean;
  }>('/api/v1/sessions', {
    method: 'POST',
    headers: anonSessionToken ? { 'X-Session-ID': anonSessionToken } : undefined,
    body: JSON.stringify({
      sessionId,
      anonSessionToken,
      playthroughId,
      playthroughOrder: playthroughId ? step.order : undefined,
      scenarioId: input.scenarioId,
      startedAt: input.startedAt,
      completedAt: input.completedAt,
      completed: true,
      contentVersion: CONTENT_VERSION,
      choices: input.choices.map(({ nodeId, choiceKey, reactionTimeMs }) => ({
        nodeId,
        choiceKey,
        reactionTimeMs,
      })),
    }),
  });
}
