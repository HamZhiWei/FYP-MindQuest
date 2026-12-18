import { motion } from 'framer-motion';

interface SpeakerPortraitProps {
  src: string;
  side: 'left' | 'right';
  active: boolean;
  pulseKey: number;
}

export default function SpeakerPortrait({ src, side, active, pulseKey }: SpeakerPortraitProps) {
  const fromX = side === 'left' ? -40 : 40;

  return (
    <motion.div
      className="relative flex h-full w-16 shrink-0 items-end justify-center sm:w-28 md:w-36"
      initial={{ opacity: 0, x: fromX }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ type: 'spring', stiffness: 260, damping: 22 }}
    >
      <motion.img
        key={active ? `${side}-${pulseKey}` : `${side}-rest`}
        src={src}
        alt=""
        aria-hidden
        draggable={false}
        className="h-[92%] w-auto max-w-full object-contain select-none"
        initial={false}
        animate={
          active
            ? { y: [0, -14, 0], scale: [1, 1.07, 1], opacity: 1 }
            : { y: [0, -5, 0], scale: 0.94, opacity: 0.78 }
        }
        transition={
          active
            ? { duration: 0.55, ease: 'easeOut' }
            : { duration: 2.6, ease: 'easeInOut' }
        }
      />
    </motion.div>
  );
}
