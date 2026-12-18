import { useState } from 'react';
import Button from '@/components/ui/Button';

export interface TimelineOption {
  key: string;
  label: string;
  week: number;
}

interface TimelinePickerProps {
  situation: string;
  options: TimelineOption[];
  onChoose: (choiceKey: string) => void;
  disabled?: boolean;
  confirmLabel?: string;
}

export default function TimelinePicker({
  situation,
  options,
  onChoose,
  disabled = false,
  confirmLabel = 'Confirm',
}: TimelinePickerProps) {
  const [selectedKey, setSelectedKey] = useState<string | null>(null);
  const sorted = [...options].sort((a, b) => a.week - b.week);

  return (
    <div className="flex w-full flex-col gap-6">
      <p className="text-xl leading-relaxed whitespace-pre-line">{situation}</p>

      <p className="text-lg font-semibold">
        Choose a date you will complete the individual assignment
      </p>

      <div className="relative px-2 pt-2 pb-6">
        <div className="absolute top-7 right-6 left-6 h-1 rounded bg-primary-300/50" aria-hidden />
        <div className="relative z-10 flex items-start justify-between gap-2">
          {sorted.map((option) => {
            const selected = selectedKey === option.key;
            return (
              <button
                key={option.key}
                type="button"
                disabled={disabled}
                onClick={() => setSelectedKey(option.key)}
                className="flex flex-1 flex-col items-center gap-2"
              >
                <span
                  className={[
                    'flex h-8 w-8 items-center justify-center rounded-full border-2 text-sm font-bold transition',
                    selected
                      ? 'border-secondary-200 bg-secondary-200 text-black'
                      : 'border-primary-300 bg-white text-primary-300',
                  ].join(' ')}
                >
                  {option.week}
                </span>
                <span className="text-center text-sm font-semibold sm:text-base">
                  Week {option.week}
                </span>
                <span className="hidden text-center text-xs text-black/70 sm:block">
                  {option.label}
                </span>
              </button>
            );
          })}
        </div>
      </div>

      <div className="flex justify-end">
        <Button
          label={confirmLabel}
          disabled={disabled || !selectedKey}
          onClick={() => {
            if (selectedKey) onChoose(selectedKey);
          }}
        />
      </div>
    </div>
  );
}
