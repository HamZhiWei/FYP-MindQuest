export interface Choice {
  nodeId: string;
  choiceKey: string;
  reactionTimeMs: number;
}

export interface SessionData {
  scenarioId: string;
  choices: Choice[];
  startedAt: string;
  completedAt: string;
  completed: boolean;
  playthroughId?: string;
  playthroughOrder?: number;
}

export interface ProfileData {
  gender?: string;
  educationCategory?: string;
  faculty?: string;
  yearOfStudy?: string;
}

export interface PSS10Answer {
  questionId: number;
  answer: number;
}

export type ScenarioId =
  | 'assignment-deadline'
  | 'sleep-decisions'
  | 'social-interaction';

export interface ScenarioMeta {
  id: ScenarioId;
  badge: string;
  label: string;
  description: string;
  image: string;
}

export type RiskBand = 'LOW' | 'MODERATE' | 'HIGH';

export interface SceneData {
  scenarioId: ScenarioId;
}
