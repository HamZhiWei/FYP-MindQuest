import { useScenarioFlow } from '@/hooks/useScenarioFlow';
import { ASSIGNMENT_START_NODE, getAssignmentNode } from '../data/nodes';

export function useAssignmentFlow() {
  return useScenarioFlow({
    scenarioId: 'assignment-deadline',
    startNodeId: ASSIGNMENT_START_NODE,
    getNode: getAssignmentNode,
  });
}
