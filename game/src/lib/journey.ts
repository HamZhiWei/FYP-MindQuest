import { PSS_PROGRESS_KEY } from '@/lib/progress';
import type { ScenarioId } from '@/types';

export interface JourneyStep {
  id: ScenarioId;
  order: number;
  path: string;
  nextPath: string;
  storageKey: string;
}

export const JOURNEY: JourneyStep[] = [
  {
    id: 'assignment-deadline',
    order: 1,
    path: '/play/assignment-deadline',
    nextPath: '/play/sleep-decisions',
    storageKey: 'assignmentSession',
  },
  {
    id: 'sleep-decisions',
    order: 2,
    path: '/play/sleep-decisions',
    nextPath: '/play/social-interaction',
    storageKey: 'sleepSession',
  },
  {
    id: 'social-interaction',
    order: 3,
    path: '/play/social-interaction',
    nextPath: '/pilot-study',
    storageKey: 'socialSession',
  },
];

export function journeyStep(scenarioId: ScenarioId): JourneyStep {
  const step = JOURNEY.find((item) => item.id === scenarioId);
  if (!step) throw new Error(`Unknown scenario: ${scenarioId}`);
  return step;
}

export function clearScenarioSessions() {
  for (const step of JOURNEY) {
    sessionStorage.removeItem(step.storageKey);
  }
  sessionStorage.removeItem(PSS_PROGRESS_KEY);
}
