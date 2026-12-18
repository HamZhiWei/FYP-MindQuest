import { ArrowLeft, ArrowRight } from 'lucide-react';
import { Fragment } from 'react';
import { useNavigate } from 'react-router-dom';
import PageShell from '@/components/layout/PageShell';
import Button from '@/components/ui/Button';
import PlaythroughScenarioCard from '@/components/ui/PlaythroughScenarioCard';
import { JOURNEY_SCENARIOS } from '@/features/pre-game/data/scenarios';
import { useGame } from '@/context/GameContext';

function ScenarioArrow() {
  return (
    <div
      className="hidden translate-y-6 items-center justify-center self-center sm:flex"
      aria-hidden
    >
      <svg
        xmlns="http://www.w3.org/2000/svg"
        className="h-8 w-8 text-primary-500"
        viewBox="0 0 20 20"
        fill="currentColor"
      >
        <path
          fillRule="evenodd"
          d="M10.293 5.293a1 1 0 011.414 0l4 4a1 1 0 010 1.414l-4 4a1 1 0 01-1.414-1.414L12.586 11H5a1 1 0 110-2h7.586l-2.293-2.293a1 1 0 010-1.414z"
          clipRule="evenodd"
        />
      </svg>
    </div>
  );
}

export default function PlaythroughMenuPage() {
  const navigate = useNavigate();
  const { setSelectedScenario } = useGame();

  function handleStart() {
    setSelectedScenario('assignment-deadline');
    navigate('/game-intro');
  }

  return (
    <PageShell maxWidth="xl">
      <div className="mb-8 text-center">
        <h1 className="mb-2 text-4xl font-bold">Scenario</h1>
        <p className="text-xl">You will play these three scenarios in order.</p>
      </div>

      <div className="mb-8 grid w-full grid-cols-1 items-center gap-6 sm:grid-cols-[1fr_auto_1fr_auto_1fr]">
        {JOURNEY_SCENARIOS.map((scenario, index) => (
          <Fragment key={scenario.id}>
            <PlaythroughScenarioCard scenario={scenario} order={index + 1} />
            {index < JOURNEY_SCENARIOS.length - 1 ? <ScenarioArrow /> : null}
          </Fragment>
        ))}
      </div>

      <div className="flex items-center justify-between">
        <Button label="Back" icon={<ArrowLeft className="size-5" aria-hidden />} onClick={() => navigate('/profile')} />
        <Button label="Next" endIcon={<ArrowRight className="size-5" aria-hidden />} onClick={handleStart} />
      </div>
    </PageShell>
  );
}
