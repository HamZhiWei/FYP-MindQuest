import { useEffect, useRef, useState } from 'react';
import { motion, MotionConfig } from 'framer-motion';
import ChoiceButton from './ChoiceButton';
import DialogueBubble from './DialogueBubble';
import SpeakerPortrait from './SpeakerPortrait';

export interface DialogueLine {
  speaker: 'A' | 'B';
  text: string;
}

export interface DialogueChoice {
  key: string;
  label: string;
}

export interface DialogueCharacters {
  leftSrc: string;
  rightSrc: string;
}

interface DialogueQuestionStageProps {
  dialogue: DialogueLine[];
  question: string;
  choices: DialogueChoice[];
  onChoose: (choiceKey: string) => void;
  disabled?: boolean;
  characters?: DialogueCharacters;
}

/**
 * Fixed-layout dialogue body (title lives in PageShell nav).
 * Bubble panel has a fixed height so line count never shifts the chrome.
 */
export default function DialogueQuestionStage({
  dialogue,
  question,
  choices,
  onChoose,
  disabled = false,
  characters,
}: DialogueQuestionStageProps) {
  const [visibleCount, setVisibleCount] = useState(1);
  const [showQuestion, setShowQuestion] = useState(false);
  const panelRef = useRef<HTMLDivElement>(null);
  const allVisible = visibleCount >= dialogue.length;

  useEffect(() => {
    setVisibleCount(1);
    setShowQuestion(false);
  }, [dialogue, question]);

  useEffect(() => {
    const panel = panelRef.current;
    if (!panel) return;
    panel.scrollTo({ top: panel.scrollHeight, behavior: 'smooth' });
  }, [visibleCount]);

  useEffect(() => {
    if (!allVisible) return;
    const timer = window.setTimeout(() => setShowQuestion(true), 1000);
    return () => window.clearTimeout(timer);
  }, [allVisible]);

  function revealNext() {
    if (disabled || allVisible) return;
    setVisibleCount((n) => Math.min(n + 1, dialogue.length));
  }

  const currentSpeaker = dialogue[Math.max(0, visibleCount - 1)]?.speaker;

  return (
    <MotionConfig reducedMotion="user">
    <div className="mx-auto flex min-h-0 w-full max-w-5xl flex-1 flex-col overflow-y-auto px-4 py-4 sm:px-8 sm:py-6">
      <div className="flex h-[min(40vh,24rem)] w-full shrink-0 items-end gap-2 sm:h-[min(46vh,26rem)] sm:gap-4">
        {characters ? (
          <SpeakerPortrait
            src={characters.leftSrc}
            side="left"
            active={currentSpeaker === 'A'}
            pulseKey={visibleCount}
          />
        ) : null}

        <section
          ref={panelRef}
          aria-label="Dialogue"
          className="thin-scrollbar h-full min-w-0 flex-1 overflow-x-hidden overflow-y-auto p-4 sm:p-5"
        >
          <div className="flex min-h-full w-full flex-col justify-end gap-3">
            {dialogue.slice(0, visibleCount).map((line, index) => (
              <DialogueBubble
                key={`${line.speaker}-${index}-${line.text.slice(0, 12)}`}
                speaker={line.speaker}
                text={line.text}
              />
            ))}
          </div>
        </section>

        {characters ? (
          <SpeakerPortrait
            src={characters.rightSrc}
            side="right"
            active={currentSpeaker === 'B'}
            pulseKey={visibleCount}
          />
        ) : null}
      </div>

      <section className="mt-4 flex w-full flex-1 flex-col pb-4">
        {!allVisible ? (
          <div className="flex flex-1 items-center justify-center">
            <button
              type="button"
              onClick={revealNext}
              disabled={disabled}
              className="rounded-full bg-secondary-200 px-6 py-2.5 text-base font-semibold transition hover:bg-secondary-100 disabled:opacity-60"
            >
              Continue
            </button>
          </div>
        ) : null}
        {showQuestion ? (
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.35 }}
            className="flex w-full flex-col gap-4"
          >
            <p className="text-xl font-semibold leading-relaxed">{question}</p>
            <div className="flex w-full flex-row flex-wrap gap-3">
              {choices.map((choice) => (
                <ChoiceButton
                  key={choice.key}
                  label={choice.label}
                  disabled={disabled}
                  onClick={() => onChoose(choice.key)}
                  className="min-w-0 flex-1 text-center text-base sm:text-lg"
                />
              ))}
            </div>
          </motion.div>
        ) : null}
      </section>
    </div>
    </MotionConfig>
  );
}
