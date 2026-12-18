import { useState } from 'react';
import Button from '@/components/ui/Button';

const DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'] as const;

const clickSound = new Audio('/assets/audio/click.wav');

export interface AssignmentCalendarOption {
  key: string;
  label: string;
  week: number;
}

interface AssignmentCalendarProps {
  situation: string;
  options: AssignmentCalendarOption[];
  onChoose: (choiceKey: string) => void;
  disabled?: boolean;
  confirmLabel?: string;
}

interface Selection {
  key: string;
  day: number;
}

export default function AssignmentCalendar({
  situation,
  options,
  onChoose,
  disabled = false,
  confirmLabel = 'Confirm',
}: AssignmentCalendarProps) {
  const [selected, setSelected] = useState<Selection | null>(null);
  const sorted = [...options].sort((a, b) => a.week - b.week);
  const lastWeekIndex = sorted.length - 1;
  const spacerRow = sorted.length + 3;
  const paperEndRow = spacerRow + 1;

  function selectDay(option: AssignmentCalendarOption, day: number) {
    if (disabled) return;
    clickSound.currentTime = 0;
    clickSound.play().catch(() => {});
    setSelected({ key: option.key, day });
  }

  return (
    <div className="flex w-full flex-col gap-6">
      <p className="text-xl leading-relaxed whitespace-pre-line">{situation}</p>

      <p className="text-lg font-semibold">
        Choose a date you will complete the individual assignment
      </p>

      <div className="mx-auto w-full max-w-xl pr-3">
        <div className="relative isolate grid grid-cols-[auto_minmax(0,1fr)] gap-x-3 gap-y-1.5 sm:gap-x-5">
          <div
            aria-hidden
            className="pointer-events-none -z-20 translate-x-2 translate-y-3 rounded-b-2xl bg-[#9b1a28]"
            style={{ gridColumn: 2, gridRow: `1 / ${paperEndRow}` }}
          />
          <div
            aria-hidden
            className="pointer-events-none -z-10 rounded-t-2xl rounded-b-lg bg-[#fbf6ee]"
            style={{ gridColumn: 2, gridRow: `1 / ${paperEndRow}` }}
          />

          <div className="relative z-10 h-8" style={{ gridColumn: 2, gridRow: 1 }}>
            <div className="absolute inset-0 rounded-t-2xl bg-[#e31d24]" />
            <div className="absolute inset-x-0 bottom-0 h-[3px] bg-[#fbf6ee]" />
          </div>

          <div
            className="relative z-10 grid grid-cols-7 px-2 pt-1"
            style={{ gridColumn: 2, gridRow: 2 }}
          >
            {DAYS.map((day) => (
              <div key={day} className="text-center text-[11px] font-bold sm:text-xs">
                {day}
              </div>
            ))}
          </div>

          {sorted.map((option, rowIndex) => {
            const weekSelected = selected?.key === option.key;
            return (
              <div key={option.key} className="contents">
                <div
                  className="relative z-10 flex items-center"
                  style={{ gridColumn: 1, gridRow: rowIndex + 3 }}
                >
                  <span
                    className={[
                      'rounded-lg px-2 py-1 text-base font-extrabold whitespace-nowrap sm:text-xl',
                      weekSelected ? 'bg-secondary-200' : '',
                    ].join(' ')}
                  >
                    Week {option.week}
                  </span>
                </div>

                <div
                  className="group relative z-10 grid grid-cols-7 gap-1 px-2 hover:z-30 sm:gap-1.5"
                  style={{ gridColumn: 2, gridRow: rowIndex + 3 }}
                >
                  <div
                    aria-hidden
                    className={[
                      'pointer-events-none absolute left-1/2 z-30 hidden w-max max-w-[14rem] -translate-x-1/2 rounded-lg bg-[#243038] px-3 py-1.5 text-center text-xs font-medium leading-snug text-white shadow-lg group-hover:block sm:max-w-xs sm:text-sm',
                      rowIndex === 0 ? 'bottom-[calc(100%+1.85rem)]' : 'bottom-[calc(100%+6px)]',
                    ].join(' ')}
                  >
                    {option.label}
                    <span className="absolute top-full left-1/2 -translate-x-1/2 border-[5px] border-transparent border-t-[#243038]" />
                  </div>

                  {DAYS.map((day, dayIndex) => {
                    const isDeadline = rowIndex === lastWeekIndex && dayIndex === DAYS.length - 1;
                    const isSelected = weekSelected && selected?.day === dayIndex;
                    return (
                      <button
                        key={day}
                        type="button"
                        disabled={disabled}
                        aria-pressed={isSelected}
                        aria-label={
                          isDeadline
                            ? `Week ${option.week} ${day}, assignment deadline. ${option.label}`
                            : `Week ${option.week} ${day}. ${option.label}`
                        }
                        onClick={() => selectDay(option, dayIndex)}
                        className={[
                          'aspect-square w-full rounded-[5px]  transition-colors',
                          disabled ? 'cursor-not-allowed opacity-60' : 'cursor-pointer',
                          isDeadline
                            ? isSelected
                              ? 'bg-[#7c1520] ring-2 ring-[#f69222] ring-offset-1 ring-offset-[#fbf6ee]'
                              : 'bg-[#7c1520] hover:bg-[#931c2a]'
                            : isSelected
                              ? 'bg-secondary-200'
                              : 'bg-[#f4efe4] hover:border-[#e0b56a] hover:bg-[#f8e7cf]',
                        ].join(' ')}
                      />
                    );
                  })}
                </div>
              </div>
            );
          })}

          <div aria-hidden className="h-2" style={{ gridColumn: 2, gridRow: spacerRow }} />
        </div>
      </div>

      <p className="text-sm text-black/70">The dark red day is the assignment deadline.</p>

     

      <div className="flex justify-end">
        <Button
          label={confirmLabel}
          disabled={disabled || !selected}
          onClick={() => {
            if (selected) onChoose(selected.key);
          }}
        />
      </div>
    </div>
  );
}
