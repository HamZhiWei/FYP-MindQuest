import type { ScenarioId } from '@/types';

export const JOURNEY_SCENARIOS: ScenarioId[] = [
  'assignment-deadline',
  'sleep-decisions',
  'social-interaction',
];

export function getPlaythroughId(): string | null {
  return sessionStorage.getItem('playthroughId');
}

export function getPlaythroughOrder(): number | null {
  const raw = sessionStorage.getItem('playthroughOrder');
  return raw ? Number(raw) : null;
}

export function isFullJourney(): boolean {
  return sessionStorage.getItem('playMode') === 'full' && !!getPlaythroughId();
}

export function setPlaythrough(id: string, order: number) {
  sessionStorage.setItem('playthroughId', id);
  sessionStorage.setItem('playthroughOrder', String(order));
  sessionStorage.setItem('playMode', 'full');
}

export function clearPlaythrough() {
  sessionStorage.removeItem('playthroughId');
  sessionStorage.removeItem('playthroughOrder');
  sessionStorage.removeItem('playMode');
}
