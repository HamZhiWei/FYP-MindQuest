import type { ReactNode } from 'react';

const hoverSound = new Audio('/assets/audio/hover.wav');
const clickSound = new Audio('/assets/audio/click.wav');

interface ButtonProps {
  label: string;
  onClick: () => void;
  disabled?: boolean;
  width?: number | string;
  height?: number | string;
  fontSize?: number | string;
  icon?: ReactNode;
  endIcon?: ReactNode;
}

export default function Button({
  label,
  onClick,
  disabled = false,
  width,
  height,
  fontSize,
  icon,
  endIcon,
}: ButtonProps) {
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
      onMouseEnter={handleMouseEnter}
      onClick={handleClick}
      disabled={disabled}
      className="group inline-flex h-14 cursor-pointer items-center gap-2 rounded-full border border-[#d08a45] bg-[#e19c50] px-8 py-2 text-xl font-bold transition duration-200 hover:-translate-y-0.5 hover:bg-[#e3a768] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-[#4c7b6f] active:scale-[0.98] motion-reduce:transition-none motion-reduce:hover:translate-y-0 disabled:hover:translate-y-0 disabled:hover:bg-[#e19c50] disabled:active:scale-100"
      style={{
        ...(width !== undefined && { width: typeof width === 'number' ? `${width}px` : width }),
        ...(height !== undefined && { height: typeof height === 'number' ? `${height}px` : height }),
        ...(fontSize !== undefined && { fontSize: typeof fontSize === 'number' ? `${fontSize}px` : fontSize }),
      }}
    >
      {icon}
      {label}
      {endIcon ? (
        <span className="inline-flex transition-transform duration-200 group-hover:translate-x-1 group-disabled:translate-x-0 motion-reduce:transition-none motion-reduce:group-hover:translate-x-0">
          {endIcon}
        </span>
      ) : null}
    </button>
  );
}
