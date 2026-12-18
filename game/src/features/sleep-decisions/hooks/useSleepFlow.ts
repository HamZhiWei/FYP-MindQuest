import { useScenarioFlow } from '@/hooks/useScenarioFlow';
import { SLEEP_START_NODE, getSleepNode, resolveSleepNext } from '../data/nodes';

export function useSleepFlow() {
  return useScenarioFlow({
    scenarioId: 'sleep-decisions',
    startNodeId: SLEEP_START_NODE,
    getNode: getSleepNode,
    resolveNext: resolveSleepNext,
  });
}
