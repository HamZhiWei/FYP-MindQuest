import { useNavigate } from 'react-router-dom';
import { clearPlayerSession } from '@/api/client';
import PageShell from '@/components/layout/PageShell';
import Button from '@/components/ui/Button';
import { useGame } from '@/context/GameContext';
import { clearScenarioSessions } from '@/lib/journey';
import { clearPlaythrough } from '@/lib/playthrough';

export default function DonePage() {
  const navigate = useNavigate();
  const { setSessionData, setSelectedScenario } = useGame();

  function handleWelcome() {
    clearPlaythrough();
    clearScenarioSessions();
    clearPlayerSession();
    setSessionData(null);
    setSelectedScenario(null);
    navigate('/welcome');
  }

  return (
    <PageShell maxWidth="lg">
      <div className="text-center">
        <h1 className="mb-4 text-4xl font-bold">All Done!</h1>
        <p className="mb-8 text-xl leading-relaxed">
          Thank you for taking part — your input helps us build a more supportive campus environment.
        </p>
        <Button label="Start Again" onClick={handleWelcome} />
      </div>
    </PageShell>
  );
}
