import type { ScenarioId } from '@/types';

export type PlaythroughPresentationType = 'phone' | 'phaser' | 'dialogue';

export interface PlaythroughPresentation {
  type: PlaythroughPresentationType;
  label: string;
  hint: string;
}

export const PLAYTHROUGH_PRESENTATION: Record<ScenarioId, PlaythroughPresentation> = {
  'assignment-deadline': {
    type: 'phone',
    label: 'Phone simulator',
    hint: 'Notifications, apps & chat-style choices',
  },
  'sleep-decisions': {
    type: 'phaser',
    label: 'Text-based',
    hint: 'Classic narrative & decision cards',
  },
  'social-interaction': {
    type: 'dialogue',
    label: 'Conversation',
    hint: 'Characters, speech bubbles & voice lines',
  },
};

export const PLAYTHROUGH_SCENARIO_LABELS: Record<ScenarioId, string> = {
  'assignment-deadline': 'Assignment Deadline',
  'sleep-decisions': 'Sleep Decisions',
  'social-interaction': 'Social Interaction',
};

export function playthroughScenarioPath(scenarioId: ScenarioId): string {
  return `/playthrough/${scenarioId}`;
}

export function playthroughScenarioPlayPath(scenarioId: ScenarioId): string {
  return `/playthrough/${scenarioId}/play`;
}
