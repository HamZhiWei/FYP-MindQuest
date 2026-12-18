import { useScenarioFlow } from '@/hooks/useScenarioFlow';
import { SOCIAL_START_NODE, getSocialNode } from '../data/nodes';

export function useSocialFlow() {
  return useScenarioFlow({
    scenarioId: 'social-interaction',
    startNodeId: SOCIAL_START_NODE,
    getNode: getSocialNode,
  });
}
