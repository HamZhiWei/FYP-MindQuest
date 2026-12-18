import { useCallback, useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { submitScenario } from '@/api/client';
import { useGame } from '@/context/GameContext';
import { journeyStep } from '@/lib/journey';
import { readScenarioProgress } from '@/lib/progress';
import type { Choice, ScenarioId, SessionData } from '@/types';

interface FlowNode {
  id: string;
  kind: string;
}

interface UseScenarioFlowOptions<TNode extends FlowNode> {
  scenarioId: ScenarioId;
  startNodeId: string;
  getNode: (id: string) => TNode;
  resolveNext?: (nextToken: string, choices: Choice[]) => string;
}

export function useScenarioFlow<TNode extends FlowNode>({
  scenarioId,
  startNodeId,
  getNode,
  resolveNext,
}: UseScenarioFlowOptions<TNode>) {
  const navigate = useNavigate();
  const { setSessionData, setSelectedScenario } = useGame();
  const step = journeyStep(scenarioId);
  const [progress] = useState(() =>
    readScenarioProgress(
      sessionStorage.getItem(step.storageKey),
      startNodeId,
      (id) => {
        try {
          getNode(id);
          return true;
        } catch {
          return false;
        }
      },
      new Date().toISOString(),
    ),
  );
  const [nodeId, setNodeId] = useState(progress.nodeId);
  const [choices, setChoices] = useState<Choice[]>(progress.choices);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const shownAtRef = useRef(Date.now());
  const startedAtRef = useRef(progress.startedAt);
  const resumedRef = useRef(false);

  const node = getNode(nodeId);

  useEffect(() => {
    setSelectedScenario(scenarioId);
  }, [scenarioId, setSelectedScenario]);

  useEffect(() => {
    shownAtRef.current = Date.now();
  }, [nodeId]);

  const finish = useCallback(
    async (finalChoices: Choice[]) => {
      const session: SessionData = {
        scenarioId,
        choices: finalChoices,
        startedAt: startedAtRef.current,
        completedAt: new Date().toISOString(),
        completed: true,
      };
      setSessionData(session);
      setError('');
      setBusy(true);
      try {
        await submitScenario({ ...session, scenarioId });
        sessionStorage.setItem(step.storageKey, JSON.stringify(session));
        const next = JOURNEY_NEXT_STORAGE[scenarioId];
        if (next) sessionStorage.removeItem(next);
        navigate(step.nextPath);
      } catch (err) {
        const raw = err instanceof Error ? err.message : 'Could not save your responses.';
        setError(
          raw === 'Failed to fetch'
            ? 'Could not reach the server. Start the backend, then try again.'
            : raw,
        );
        setBusy(false);
      }
    },
    [navigate, scenarioId, setSessionData, step.nextPath, step.storageKey],
  );

  useEffect(() => {
    if (resumedRef.current) return;
    if (!progress.completed && progress.nodeId !== 'end') return;
    resumedRef.current = true;
    if (progress.completed) navigate(step.nextPath, { replace: true });
    else void finish(progress.choices);
  }, [finish, navigate, progress, step.nextPath]);

  const choose = useCallback(
    (choiceKey: string, nextToken: string) => {
      if (busy || node.kind === 'end') return;
      setBusy(true);
      setError('');

      const entry: Choice = {
        nodeId: node.id,
        choiceKey,
        reactionTimeMs: Math.max(0, Date.now() - shownAtRef.current),
      };
      const nextChoices = [...choices, entry];
      setChoices(nextChoices);

      const nextId = resolveNext ? resolveNext(nextToken, nextChoices) : nextToken;
      sessionStorage.setItem(
        step.storageKey,
        JSON.stringify({ choices: nextChoices, nodeId: nextId, startedAt: startedAtRef.current }),
      );
      if (nextId === 'end') {
        void finish(nextChoices);
        return;
      }

      setNodeId(nextId);
      setBusy(false);
    },
    [busy, choices, finish, node, resolveNext, step.storageKey],
  );

  const retry = useCallback(() => {
    if (!choices.length) return;
    void finish(choices);
  }, [choices, finish]);

  return {
    node,
    busy,
    error,
    choose,
    retry,
    choiceCount: choices.length,
  };
}

const JOURNEY_NEXT_STORAGE: Partial<Record<ScenarioId, string>> = {
  'assignment-deadline': 'sleepSession',
  'sleep-decisions': 'socialSession',
};
