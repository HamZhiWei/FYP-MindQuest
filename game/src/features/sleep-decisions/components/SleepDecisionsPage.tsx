import type { ReactNode } from 'react';
import PageShell from '@/components/layout/PageShell';
import SaveError from '@/components/ui/SaveError';
import ScenarioStage from '@/components/scenario/ScenarioStage';
import DigitalClockPicker from './DigitalClockPicker';
import { useSleepFlow } from '../hooks/useSleepFlow';

const EMPHASIS = ['wake up time', 'bedtime'];

function renderSituation(text: string): ReactNode[] {
  return text.split(/(wake up time|bedtime)/gi).map((part, index) => {
    if (!EMPHASIS.includes(part.toLowerCase())) {
      return <span key={index}>{part}</span>;
    }
    return (
      <span key={index} className="text-xl font-extrabold uppercase tracking-wide">
        {part}
      </span>
    );
  });
}

export default function SleepDecisionsPage() {
  const { node, busy, error, choose, retry } = useSleepFlow();

  if (node.kind === 'end') {
    return (
      <PageShell title="Sleep Decision">
        <SaveError message={error} onRetry={retry} />
        {error ? null : <p className="text-center text-xl">Finishing…</p>}
      </PageShell>
    );
  }

  if (node.kind === 'clock') {
    return (
      <PageShell maxWidth="lg" title={node.title}>
        <SaveError message={error} onRetry={retry} />
        <div className="flex w-full flex-col items-center gap-6">
          <p className="w-full rounded-3xl bg-secondary-100 p-4 text-xl font-semibold leading-relaxed">
            {renderSituation(node.situation)}
          </p>
          <DigitalClockPicker
            key={node.id}
            initialTime={node.initialTime}
            disabled={busy}
            onConfirm={(time) => {
              choose(`${node.keyPrefix}_${time}`, node.next);
            }}
          />
        </div>
      </PageShell>
    );
  }

  return (
    <PageShell maxWidth="lg" title={node.title}>
      <SaveError message={error} onRetry={retry} />
      <ScenarioStage
        image={node.image}
        imageClassName="border-4 border-white"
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
