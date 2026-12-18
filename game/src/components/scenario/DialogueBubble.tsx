import { motion } from 'framer-motion';

interface DialogueBubbleProps {
  speaker: 'A' | 'B';
  text: string;
}

export default function DialogueBubble({ speaker, text }: DialogueBubbleProps) {
  const isA = speaker === 'A';

  return (
    <div className={['flex w-full', isA ? 'justify-start' : 'justify-end'].join(' ')}>
      <motion.div
        initial={{ opacity: 0, x: isA ? -24 : 24, y: 8 }}
        animate={{ opacity: 1, x: 0, y: 0 }}
        transition={{ type: 'spring', stiffness: 420, damping: 28 }}
        className={[
          'relative w-fit max-w-[78%] rounded-2xl px-4 py-3 text-lg leading-snug text-black',
          isA ? 'bg-[#edd7c2]' : 'bg-[#e19c50]',
        ].join(' ')}
      >
        <span
          aria-hidden
          className={
            isA
              ? 'absolute bottom-3 -left-2 border-y-[7px] border-r-[10px] border-y-transparent border-r-[#edd7c2]'
              : 'absolute top-1/2 -right-2 -translate-y-1/2 border-y-[7px] border-l-[10px] border-y-transparent border-l-[#e19c50]'
          }
        />
        <p className="sr-only">{isA ? 'Speaker A' : 'Speaker B'}</p>
        <p>{text}</p>
      </motion.div>
    </div>
  );
}
