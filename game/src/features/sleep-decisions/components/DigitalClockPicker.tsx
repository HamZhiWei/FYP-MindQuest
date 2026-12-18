import { useEffect, useState } from 'react';
import { createPortal } from 'react-dom';
import type { WheelEvent } from 'react';

interface DigitalClockPickerProps {
  initialTime?: string;
  disabled?: boolean;
  /** Fires when the user confirms a time inside the picker */
  onConfirm: (time: string) => void;
}

export default function DigitalClockPicker({
  initialTime = '22:00',
  disabled = false,
  onConfirm,
}: DigitalClockPickerProps) {
  const [isOpen, setIsOpen] = useState(false);
  const [time, setTime] = useState(initialTime);

  const [initialHour, initialMinute] = initialTime.split(':').map(Number);
  const [hour, setHour] = useState(initialHour);
  const [minute, setMinute] = useState(initialMinute);

  const formatTime = (h: number, m: number) =>
    `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}`;

  useEffect(() => {
    if (!isOpen) return;
    const previous = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    return () => {
      document.body.style.overflow = previous;
    };
  }, [isOpen]);

  const changeHour = (amount: number) => {
    setHour((prev) => (prev + amount + 24) % 24);
  };

  const changeMinute = (amount: number) => {
    setMinute((prev) => (prev + amount + 60) % 60);
  };

  const openPicker = () => {
    if (disabled) return;
    const [h, m] = time.split(':').map(Number);
    setHour(h);
    setMinute(m);
    setIsOpen(true);
  };

  const closePicker = () => {
    setIsOpen(false);
  };

  const confirmTime = () => {
    if (disabled) return;
    const selected = formatTime(hour, minute);
    setTime(selected);
    setIsOpen(false);
    onConfirm(selected);
  };

  const handleWheel = (
    event: WheelEvent<HTMLDivElement>,
    change: (amount: number) => void,
  ) => {
    event.preventDefault();
    change(event.deltaY > 0 ? 1 : -1);
  };

  const WheelColumn = ({
    label,
    value,
    max,
    change,
  }: {
    label: string;
    value: number;
    max: number;
    change: (amount: number) => void;
  }) => {
    const getValue = (offset: number) => (value + offset + max + 1) % (max + 1);

    return (
      <div className="flex flex-1 flex-col items-center gap-2">
        <span className="rounded-full bg-[#cde9e5] px-5 py-2 text-sm font-bold tracking-wide text-[#168c85]">
          {label}
        </span>

        <div
          className="flex h-48 w-full select-none flex-col items-center justify-center overflow-hidden rounded-2xl border-2 border-[#c8dedb] bg-white/70 p-2"
          onWheel={(e) => handleWheel(e, change)}
        >
          <button
            type="button"
            aria-label={`Increase ${label.toLowerCase()}`}
            onClick={() => change(-1)}
            className="flex h-8 items-center text-2xl font-bold text-[#168c85] hover:scale-110"
          >
            ⌃
          </button>

          <button
            type="button"
            onClick={() => change(-1)}
            className="h-10 text-xl text-[#a9c9c7] hover:text-[#168c85]"
          >
            {String(getValue(-1)).padStart(2, '0')}
          </button>

          <button
            type="button"
            aria-label={`Select ${label.toLowerCase()} ${value}`}
            className="w-full rounded-xl bg-[#cde9e5] py-2 text-4xl font-bold tabular-nums text-[#168c85]"
          >
            {String(value).padStart(2, '0')}
          </button>

          <button
            type="button"
            onClick={() => change(1)}
            className="h-10 text-xl text-[#a9c9c7] hover:text-[#168c85]"
          >
            {String(getValue(1)).padStart(2, '0')}
          </button>

          <button
            type="button"
            aria-label={`Decrease ${label.toLowerCase()}`}
            onClick={() => change(1)}
            className="flex h-8 items-center text-2xl font-bold text-[#168c85] hover:scale-110"
          >
            ⌄
          </button>
        </div>
      </div>
    );
  };

  const overlay =
    isOpen &&
    createPortal(
      <div
        className="fixed inset-0 z-50 flex items-center justify-center p-4"
        role="dialog"
        aria-modal="true"
        aria-label="Set time"
      >
        <button
          type="button"
          aria-label="Close time picker"
          className="absolute inset-0 bg-black/45"
          onClick={closePicker}
        />

        <div className="relative z-10 w-full max-w-sm rounded-3xl border-4 border-[#168c85] bg-[#fff9e9] p-4 shadow-2xl">
          <div className="mb-4 flex gap-3">
            <WheelColumn label="HOUR" value={hour} max={23} change={changeHour} />
            <WheelColumn label="MINUTE" value={minute} max={59} change={changeMinute} />
          </div>

          <p className="mb-3 text-center text-sm text-[#52746d]">
            Scroll up or down to adjust the time
          </p>

          <div className="mb-3 text-center text-2xl font-bold text-[#168c85]">
            {formatTime(hour, minute)}
          </div>

          <div className="flex gap-2">
            <button
              type="button"
              onClick={closePicker}
              className="flex-1 rounded-full border-2 border-[#168c85] bg-white py-3 text-lg font-bold text-[#168c85] transition hover:bg-[#e9f8f5]"
            >
              Cancel
            </button>
            <button
              type="button"
              disabled={disabled}
              onClick={confirmTime}
              className="flex-1 rounded-full bg-[#168c85] py-3 text-lg font-bold text-white shadow transition hover:bg-[#11766f] active:scale-95 disabled:opacity-60"
            >
              Confirm
            </button>
          </div>
        </div>
      </div>,
      document.body,
    );

  return (
    <div className="mx-auto w-full max-w-sm">
      <button
        type="button"
        disabled={disabled}
        onClick={openPicker}
        aria-label={`Selected time ${time}. Click to change time.`}
        className="group w-full rounded-[2.5rem] border-[10px] border-[#168c85] bg-[#80bddd] p-5 shadow-lg transition hover:brightness-105 disabled:opacity-60"
      >
        <div className="rounded-2xl py-5 text-center">
          <span className="font-mono text-6xl font-bold tracking-widest text-[#fff9e9] sm:text-7xl">
            {time}
          </span>
        </div>
        <p className="text-center text-xs font-semibold text-[#e9f8f5]">
          CLICK TO SET TIME
        </p>
      </button>

      {overlay}
    </div>
  );
}
