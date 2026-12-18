import { ArrowRight } from 'lucide-react';
import { useState } from 'react';
import type { ChangeEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import PageShell from '@/components/layout/PageShell';
import Button from '@/components/ui/Button';

const clickSound = new Audio('/assets/audio/click.wav');

export default function PilotStudyPage() {
  const navigate = useNavigate();
  const [agreed, setAgreed] = useState(false);
  const [showTip, setShowTip] = useState(false);

  function playClick() {
    clickSound.currentTime = 0;
    clickSound.play().catch(() => {});
  }

  function handleAgree(event: ChangeEvent<HTMLInputElement>) {
    playClick();
    setAgreed(event.target.checked);
    if (event.target.checked) setShowTip(false);
  }

  function handleNext() {
    if (!agreed) {
      setShowTip(true);
      return;
    }
    playClick();
    navigate('/pss10');
  }

  return (
    <PageShell title="A few more questions" maxWidth="lg">
      <p className="mb-6 text-xl leading-relaxed">
        To help us check how the game relates to everyday stress, would you answer 10 short
        questions about the last month? This is optional and anonymous.
      </p>
      <p className="mb-6 rounded-2xl bg-white/70 px-4 py-3 text-base leading-relaxed">
        This is not a clinical diagnosis. Your answers are used for research, to compare the
        game with how stressed you have felt.
      </p>

      <label
        className={[
          'mb-4 flex cursor-pointer items-center gap-3 rounded-lg p-2 text-xl select-none',
          showTip ? 'ring-2 ring-secondary-200' : '',
        ].join(' ')}
      >
        <input
          type="checkbox"
          checked={agreed}
          onChange={handleAgree}
          className="h-5 w-5 cursor-pointer accent-secondary-200"
        />
        I understand and agree
      </label>

      {showTip ? (
        <p role="alert" className="mb-4 text-center text-base font-semibold">
          Please tick “I understand and agree” before continuing.
        </p>
      ) : null}

      <div className="mb-6 flex justify-end">
        <Button label="Next" endIcon={<ArrowRight className="size-5" aria-hidden />} onClick={handleNext} />
      </div>

      <button
        type="button"
        onClick={() => {
          playClick();
          navigate('/results');
        }}
        className="w-full text-center text-base font-semibold underline underline-offset-2"
      >
        No thanks, skip
      </button>
    </PageShell>
  );
}
