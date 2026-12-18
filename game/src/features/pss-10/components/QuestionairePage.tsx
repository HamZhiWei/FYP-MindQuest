import { ArrowLeft, ArrowRight } from 'lucide-react';
import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ApiError, submitPSS10 } from '@/api/client';
import PageShell from '@/components/layout/PageShell';
import ChoiceButton from '@/components/scenario/ChoiceButton';
import Button from '@/components/ui/Button';
import SaveError from '@/components/ui/SaveError';
import { useGame } from '@/context/GameContext';
import { PSS_PROGRESS_KEY, readPssProgress } from '@/lib/progress';
import type { PSS10Answer } from '@/types';
import { PSS10_OPTIONS, PSS10_QUESTIONS } from '../data/questions';

const ADVANCE_DELAY_MS = 220;

export default function QuestionairePage() {
  const navigate = useNavigate();
  const { setPss10Answers, profileData } = useGame();
  const figure = profileData.gender === 'Female' ? 'girl' : 'boy';
  const [saved] = useState(() => readPssProgress(sessionStorage.getItem(PSS_PROGRESS_KEY), PSS10_QUESTIONS.length));
  const [current, setCurrent] = useState(saved.current);
  const [answers, setAnswers] = useState<(number | null)[]>(saved.answers);
  const [advancing, setAdvancing] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [showSelectTip, setShowSelectTip] = useState(false);
  const [showHint, setShowHint] = useState(false);
  const [imageMissing, setImageMissing] = useState(false);
  const [error, setError] = useState('');

  const question = PSS10_QUESTIONS[current];
  const selected = answers[current];
  const isLast = current === PSS10_QUESTIONS.length - 1;
  const locked = advancing || submitting;

  useEffect(() => {
    sessionStorage.setItem(PSS_PROGRESS_KEY, JSON.stringify({ current, answers }));
  }, [current, answers]);

  useEffect(() => {
    setShowSelectTip(false);
    setShowHint(false);
    setImageMissing(false);
    const selectedButton = document.querySelector<HTMLButtonElement>('[data-pss-selected="true"]');
    selectedButton?.focus();
    selectedButton?.scrollIntoView({ block: 'nearest' });
  }, [current]);

  function handleSelect(value: number) {
    if (locked) return;
    setShowSelectTip(false);
    const nextAnswers = [...answers];
    nextAnswers[current] = value;
    setAnswers(nextAnswers);
    if (isLast) return;
    setAdvancing(true);
    window.setTimeout(() => {
      setCurrent((index) => index + 1);
      setAdvancing(false);
    }, ADVANCE_DELAY_MS);
  }

  async function finishSurvey(completed: PSS10Answer[]) {
    setPss10Answers(completed);
    setSubmitting(true);
    setError('');
    try {
      await submitPSS10(completed);
      navigate('/results');
    } catch (err) {
      if (err instanceof ApiError && err.status === 409) {
        navigate('/results');
        return;
      }
      setError(err instanceof Error ? err.message : 'Could not save your answers.');
      setSubmitting(false);
    }
  }

  function handleNext() {
    if (locked) return;
    if (selected === null) {
      setShowSelectTip(true);
      return;
    }
    if (isLast) {
      const completed: PSS10Answer[] = answers.map((answer, index) => ({
        questionId: index + 1,
        answer: answer ?? 0,
      }));
      void finishSurvey(completed);
      return;
    }
    setCurrent((index) => index + 1);
  }

  function handleBack() {
    if (locked) return;
    if (current === 0) {
      navigate('/pilot-study');
      return;
    }
    setCurrent((index) => index - 1);
  }

  return (
    <PageShell title="Last month" subtitle={`${current + 1} / ${PSS10_QUESTIONS.length}`} maxWidth="lg">
      {imageMissing ? null : (
        <img
          src={`/images/pss-10/pss_10_q${question.id}_${figure}.png`}
          alt=""
          className="mx-auto mb-6 h-36 w-auto max-w-full object-contain"
          onError={() => setImageMissing(true)}
        />
      )}

      <div className="mb-6">
        <p className="text-xl font-semibold leading-snug">{question.text}</p>
        <button
          type="button"
          onClick={() => setShowHint((open) => !open)}
          className="mt-2 text-sm font-semibold underline underline-offset-2"
        >
          {showHint ? 'Hide explanation' : 'What does this mean?'}
        </button>
        {showHint ? <p className="mt-2 text-base leading-relaxed">{question.hint}</p> : null}
      </div>

      <div
        className={[
          'mb-4 flex flex-row gap-3 rounded-2xl',
          showSelectTip ? 'ring-2 ring-secondary-200' : '',
        ].join(' ')}
      >
        {PSS10_OPTIONS.map((option) => (
          <ChoiceButton
            key={option.value}
            label={option.label}
            selected={selected === option.value}
            disabled={locked}
            onClick={() => handleSelect(option.value)}
          />
        ))}
      </div>

      {showSelectTip ? (
        <p role="alert" className="mb-4 text-center text-base font-semibold">
          Please choose one option before {isLast ? 'submitting' : 'continuing'}.
        </p>
      ) : null}

      <SaveError message={error} onRetry={handleNext} />

      {submitting ? <p className="mb-4 text-center text-base">Saving your answers…</p> : null}

      <div className="flex items-center justify-between">
        <Button label="Back" icon={<ArrowLeft className="size-5" aria-hidden />} onClick={handleBack} disabled={locked} />
        <Button
          label={isLast ? (submitting ? 'Submitting…' : 'Submit') : 'Next'}
          endIcon={isLast ? undefined : <ArrowRight className="size-5" aria-hidden />}
          onClick={handleNext}
          disabled={locked}
        />
      </div>
    </PageShell>
  );
}
