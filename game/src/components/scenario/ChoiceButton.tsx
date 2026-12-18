interface ChoiceButtonProps {
  label: string;
  onClick: () => void;
  disabled?: boolean;
  selected?: boolean;
  className?: string;
}

const hoverSound = new Audio('/assets/audio/hover.wav');
const clickSound = new Audio('/assets/audio/click.wav');

export default function ChoiceButton({
  label,
  onClick,
  disabled = false,
  selected = false,
  className = '',
}: ChoiceButtonProps) {
  function handleMouseEnter() {
    if (disabled) return;
    hoverSound.currentTime = 0;
    hoverSound.play().catch(() => {});
  }

  function handleClick() {
    if (disabled) return;
    clickSound.currentTime = 0;
    clickSound.play().catch(() => {});
    onClick();
  }

  return (
    <button
      type="button"
      onMouseEnter={handleMouseEnter}
      onClick={handleClick}
      disabled={disabled}
      aria-pressed={selected}
      data-pss-selected={selected ? 'true' : undefined}
      className={[
        'w-full rounded-2xl border px-4 py-4 text-left text-lg font-semibold leading-snug transition',
        selected
          ? 'border-secondary-100 bg-secondary-100 text-black ring-2 ring-black/25'
          : 'border-primary-200/40 bg-primary-300/80 text-white hover:border-primary-200 hover:bg-primary-300',
        disabled ? 'cursor-not-allowed opacity-60' : 'cursor-pointer',
        className,
      ].join(' ')}
    >
      {label}
    </button>
  );
}
