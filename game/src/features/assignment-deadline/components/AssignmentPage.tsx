import PageShell from '@/components/layout/PageShell';
import SaveError from '@/components/ui/SaveError';
import ScenarioStage from '@/components/scenario/ScenarioStage';
import AssignmentCalendar from './AssignmentCalendar';
import { useAssignmentFlow } from '../hooks/useAssignmentFlow';

export default function AssignmentPage() {
  const { node, busy, error, choose, retry } = useAssignmentFlow();

  if (node.kind === 'end') {
    return (
      <PageShell title="Assignment Deadline">
        <SaveError message={error} onRetry={retry} />
        {error ? null : <p className="text-center text-xl">Finishing…</p>}
      </PageShell>
    );
  }

  if (node.kind === 'timeline') {
    return (
      <PageShell maxWidth="lg" title={node.title}>
        <SaveError message={error} onRetry={retry} />
        <AssignmentCalendar
          situation={node.situation}
          options={node.options.map(({ key, label, week }) => ({ key, label, week }))}
          disabled={busy}
          onChoose={(choiceKey) => {
            const option = node.options.find((o) => o.key === choiceKey);
            if (!option) return;
            choose(option.key, option.next);
          }}
        />
      </PageShell>
    );
  }

  return (
    <PageShell maxWidth="lg" title={node.title}>
      <SaveError message={error} onRetry={retry} />
      <ScenarioStage
        image={node.image}
        situation={node.situation}
        choices={node.choices.map(({ key, label }) => ({ key, label }))}
        disabled={busy}
        onChoose={(choiceKey) => {
          const option = node.choices.find((c) => c.key === choiceKey);
          if (!option) return;
          choose(option.key, option.next);
        }}
      />
    </PageShell>
  );
}
