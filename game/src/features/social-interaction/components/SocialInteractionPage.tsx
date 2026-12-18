import PageShell from '@/components/layout/PageShell';
import SaveError from '@/components/ui/SaveError';
import DialogueQuestionStage from '@/components/scenario/DialogueQuestionStage';
import { useSocialFlow } from '../hooks/useSocialFlow';

export default function SocialInteractionPage() {
  const { node, busy, error, choose, retry } = useSocialFlow();

  if (node.kind === 'end') {
    return (
      <PageShell layout="fill" maxWidth="full" title="Social Interaction">
        <SaveError message={error} onRetry={retry} />
        {error ? null : <p className="flex flex-1 items-center justify-center text-xl">Finishing…</p>}
      </PageShell>
    );
  }

  return (
    <PageShell
      layout="fill"
      maxWidth="full"
      title={node.title}
      subtitle={`${node.indicatorLabel} (${node.sceneLabel})`}
    >
      <SaveError message={error} onRetry={retry} />
      <DialogueQuestionStage
        key={node.id}
        characters={{
          leftSrc: '/images/social-interaction/boy_left.png',
          rightSrc: '/images/social-interaction/boy_right.png',
        }}
        dialogue={node.dialogue}
        question={node.question}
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
