import { ArrowLeft, ArrowRight } from 'lucide-react';
import { useState } from 'react';
import type { ChangeEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import PageShell from '@/components/layout/PageShell';
import Button from '@/components/ui/Button';
import { readConsent, writeConsent } from '@/lib/progress';

const clickSound = new Audio('/assets/audio/click.wav');

const CONSENT_POINTS: string[] = [
  'Your responses are anonymous',
  'No personal identity will be collected',
  'Data will only be used for research and analysis',
  'This is NOT a diagnosis tool',
];

export default function ConsentPage() {
  const navigate = useNavigate();
  const [agreed, setAgreed] = useState(() => readConsent());
  const [showConsentTip, setShowConsentTip] = useState(false);

  function handleNext() {
    if (!agreed) {
      setShowConsentTip(true);
      return;
    }
    setShowConsentTip(false);
    writeConsent(true);
    navigate('/profile');
  }

  function handleClick(e: ChangeEvent<HTMLInputElement>) {
    clickSound.currentTime = 0;
    clickSound.play().catch(() => {});
    const next = e.target.checked;
    setAgreed(next);
    writeConsent(next);
    if (next) setShowConsentTip(false);
  }

  return (
    <PageShell>
      <h1 className="mb-6 text-4xl font-bold">Your Privacy Matters</h1>
      <ul className="mb-6 space-y-3">
        {CONSENT_POINTS.map((point) => (
          <li key={point} className="flex items-start gap-3 text-xl">
            <span className="mt-1 shrink-0">•</span>
            {point}
          </li>
        ))}
      </ul>
      <p className="mb-6 text-xl">
        By continuing, you agree to participate in this study.
      </p>

      <label
        className={[
          'mb-4 flex cursor-pointer items-center gap-3 rounded-lg p-2 text-xl select-none',
          showConsentTip ? 'ring-2 ring-secondary-200' : '',
        ].join(' ')}
      >
        <input
          type="checkbox"
          checked={agreed}
          onChange={handleClick}
          className="h-5 w-5 cursor-pointer accent-secondary-200"
        />
        I understand and agree
      </label>

      {showConsentTip && (
        <p role="alert" className="mb-4 text-center text-base font-semibold">
          Please tick &ldquo;I understand and agree&rdquo; before continuing.
        </p>
      )}

      <div className="flex items-center justify-between">
        <Button label="Back" icon={<ArrowLeft className="size-5" aria-hidden />} onClick={() => navigate('/welcome-info')} />
        <Button label="Next" endIcon={<ArrowRight className="size-5" aria-hidden />} onClick={handleNext} />
      </div>
    </PageShell>
  );
}
