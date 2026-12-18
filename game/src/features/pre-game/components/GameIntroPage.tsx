import { ArrowLeft, Play } from 'lucide-react';
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { initSession, startPlaythrough } from '@/api/client';
import PageShell from '@/components/layout/PageShell';
import Button from '@/components/ui/Button';
import SaveError from '@/components/ui/SaveError';
import { useGame } from '@/context/GameContext';
import { clearScenarioSessions } from '@/lib/journey';
import { profileIsComplete, readConsent } from '@/lib/progress';

export default function GameIntroPage() {
  const navigate = useNavigate();
  const { profileData } = useGame();
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState('');

  async function handleStart() {
    if (starting) return;
    if (!readConsent() || !profileIsComplete(profileData)) {
      navigate(!readConsent() ? '/consent' : '/profile', { replace: true });
      return;
    }
    setStarting(true);
    setError('');
    try {
      clearScenarioSessions();
      await initSession(profileData);
      await startPlaythrough();
      navigate('/play/assignment-deadline');
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Could not start the study.';
      setError(
        message === 'Failed to fetch'
          ? 'Could not reach the server. Start the backend, then try again.'
          : message,
      );
      setStarting(false);
    }
  }

  return (
    <PageShell>
      <h1 className="mb-5 text-4xl font-bold">Game Intro</h1>
      <div className="mb-8 space-y-4 text-xl leading-relaxed">
        <p>You will be placed in a situation.</p>
        <p>Choose what you would most likely do.</p>
        <p>Just be yourself — no right or wrong answers</p>
      </div>
      <SaveError message={error} onRetry={() => void handleStart()} />
      <div className="flex items-center justify-between">
        <Button label="Back" icon={<ArrowLeft className="size-5" aria-hidden />} onClick={() => navigate('/scenarios')} disabled={starting} />
        <Button
          label={starting ? 'Starting…' : 'Start'}
          icon={<Play className="size-5" aria-hidden />}
          onClick={() => void handleStart()}
          disabled={starting}
        />
      </div>
    </PageShell>
  );
}
