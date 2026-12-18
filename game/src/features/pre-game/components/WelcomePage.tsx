import { ArrowRight, CirclePlay } from 'lucide-react';
import { motion, useReducedMotion } from 'framer-motion';
import { useNavigate } from 'react-router-dom';

const hoverSound = new Audio('/assets/audio/hover.wav');
const clickSound = new Audio('/assets/audio/click.wav');

const ink = '#243f3b';
const teal = '#3f6d64';
const body = '#2f524c';

function rise(delay: number, reduce: boolean | null) {
  if (reduce) return {};
  return {
    initial: { opacity: 0, y: 14 },
    animate: { opacity: 1, y: 0 },
    transition: { duration: 0.55, delay, ease: 'easeOut' as const },
  };
}

function BeginButton({ onClick }: { onClick: () => void }) {
  return (
    <button
      type="button"
      onMouseEnter={() => {
        hoverSound.currentTime = 0;
        hoverSound.play().catch(() => {});
      }}
      onClick={() => {
        clickSound.currentTime = 0;
        clickSound.play().catch(() => {});
        onClick();
      }}
      className="group inline-flex h-14 cursor-pointer items-center gap-2 rounded-full border-[1.5px] border-[#d08a45] bg-[#e19c50] px-8 text-lg font-semibold text-[#1a1a1a] transition duration-200 hover:-translate-y-0.5 hover:bg-[#e3a768] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-[#4c7b6f] active:scale-[0.98] motion-reduce:transition-none motion-reduce:hover:translate-y-0"
    >
      <CirclePlay className="size-5" aria-hidden />
      Let's Begin
      <ArrowRight className="size-5 transition-transform duration-200 group-hover:translate-x-1 motion-reduce:transition-none motion-reduce:group-hover:translate-x-0" aria-hidden />
    </button>
  );
}

function Plant({ className }: { className: string }) {
  return (
    <svg className={className} viewBox="0 0 48 72" fill="none" aria-hidden>
      <path d="M24 70V34" stroke="#243f3b" strokeWidth="2" strokeLinecap="round" />
      <path d="M24 50c-10 1-16-6-14-14 6 1 12 6 14 14z" fill="#bff3ed" stroke="#243f3b" strokeWidth="1.6" />
      <path d="M24 42c10-1 16-8 13-16-6 2-11 7-13 16z" fill="#d7f0ea" stroke="#243f3b" strokeWidth="1.6" />
      <circle cx="24" cy="22" r="6" fill="#e19c50" stroke="#243f3b" strokeWidth="1.6" />
    </svg>
  );
}

function HeroScene({ reduce }: { reduce: boolean | null }) {
  return (
    <motion.div className="mx-auto w-full max-w-[440px]" {...rise(0.2, reduce)}>
    <motion.div
      className="relative aspect-square w-full"
      animate={reduce ? undefined : { y: [0, -6, 0] }}
      transition={reduce ? undefined : { duration: 5.5, repeat: Infinity, ease: 'easeInOut' }}
    >
      <div className="absolute inset-[8%] rounded-full bg-[#d7f0ea]" aria-hidden />
      <div className="absolute bottom-[14%] left-1/2 h-4 w-40 -translate-x-1/2 rounded-full bg-[#4c7b6f]/15" aria-hidden />
      <img
        src="/images/social-interaction/girl_left.png"
        alt="Smiling student"
        className="absolute bottom-[16%] left-1/2 z-10 w-[58%] -translate-x-1/2 object-contain"
      />
      <Plant className="absolute bottom-[12%] left-[6%] z-10 h-24 w-16" />
      <Plant className="absolute bottom-[14%] right-[4%] z-10 h-28 w-16 -scale-x-100" />
      <motion.div
        className="absolute top-[10%] right-[8%] z-20"
        animate={reduce ? undefined : { y: [0, -5, 0] }}
        transition={reduce ? undefined : { duration: 4.2, repeat: Infinity, ease: 'easeInOut' }}
        aria-hidden
      >
        <svg width="72" height="64" viewBox="0 0 72 64" fill="none">
          <path
            d="M8 8h48a8 8 0 0 1 8 8v22a8 8 0 0 1-8 8H28L16 58V46H8a8 8 0 0 1-8-8V16a8 8 0 0 1 8-8z"
            fill="white"
            stroke="#243f3b"
            strokeWidth="1.6"
          />
          <path d="M32 28c0-4 3-7 6.5-7 2 0 3.5 1 4.5 2.4 1-1.4 2.5-2.4 4.5-2.4 3.5 0 6.5 3 6.5 7 0 6-11 11-11 11S32 34 32 28z" fill="#e19c50" />
        </svg>
      </motion.div>
      {[
        'left-[12%] top-[18%]',
        'right-[18%] top-[38%]',
        'left-[18%] bottom-[28%]',
      ].map((place, index) => (
        <motion.span
          key={place}
          className={`absolute ${place} text-[#e19c50]`}
          aria-hidden
          animate={reduce ? undefined : { opacity: [0.45, 1, 0.45] }}
          transition={reduce ? undefined : { duration: 2.8, repeat: Infinity, delay: index * 0.4, ease: 'easeInOut' }}
        >
          <svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor">
            <path d="M8 0l1.6 5.2L15 6.2 11 9.6 12.4 15 8 12.2 3.6 15 5 9.6 1 6.2l5.4-1z" />
          </svg>
        </motion.span>
      ))}
    </motion.div>
    </motion.div>
  );
}

export default function WelcomePage() {
  const navigate = useNavigate();
  const reduce = useReducedMotion();
  const begin = () => navigate('/welcome-info');

  return (
    <main className="relative flex min-h-dvh items-center justify-center overflow-hidden bg-primary-200 p-8 font-custom text-[#243f3b]">
      <div className="pointer-events-none absolute -top-36 -right-28 size-[28rem] rounded-full bg-primary-100" aria-hidden />
      <div className="pointer-events-none absolute -bottom-40 -left-32 size-[26rem] rounded-full bg-primary-100" aria-hidden />

      <section className="relative z-10 grid w-full max-w-2xl items-center gap-8 sm:grid-cols-2">
        <div className="flex flex-col items-center text-center sm:items-start sm:text-left">
          <motion.p
            className="mb-5 rounded-full bg-primary-100 px-4 py-1.5 text-xs font-medium tracking-[0.16em] text-[#2f524c] sm:text-sm"
            {...rise(0.08, reduce)}
          >
            YOUR WELLBEING JOURNEY
          </motion.p>
          <motion.h1 className="mb-4" {...rise(0.16, reduce)}>
            <span className="block text-4xl font-bold leading-none sm:text-5xl" style={{ color: ink }}>
              Welcome to
            </span>
            <span className="mt-1 block text-5xl font-extrabold leading-none sm:text-6xl lg:text-7xl" style={{ color: teal }}>
              MindQuest.
            </span>
          </motion.h1>
          <motion.p className="mb-3 text-xl font-medium" style={{ color: ink }} {...rise(0.26, reduce)}>
            A little time for yourself.
          </motion.p>
          <motion.p
            className="max-w-md text-lg leading-relaxed"
            style={{ color: body }}
            {...rise(0.34, reduce)}
          >
            Explore your thoughts, feelings and wellbeing through a short interactive experience.
          </motion.p>
          <motion.div className="mt-8 hidden sm:block" {...rise(0.44, reduce)}>
            <BeginButton onClick={begin} />
          </motion.div>
        </div>

        <HeroScene reduce={reduce} />

        <motion.div className="flex justify-center sm:hidden" {...rise(0.44, reduce)}>
          <BeginButton onClick={begin} />
        </motion.div>
      </section>
    </main>
  );
}
