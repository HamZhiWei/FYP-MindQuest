import {
  ArrowLeft,
  ArrowRight,
  BookOpen,
  ChartColumn,
  ChevronLeft,
  ChevronRight,
  Clock,
  Download,
  Info,
  ListChecks,
  MessageCircle,
  Moon,
  Timer,
  Users,
} from 'lucide-react';
import type { LucideIcon } from 'lucide-react';
import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getPersonalizedTips, type BehaviourGroup, type SuggestionCard } from '@/api/client';
import PageShell from '@/components/layout/PageShell';
import Button from '@/components/ui/Button';
import { useGame } from '@/context/GameContext';

type ThemeId = 'sleep' | 'social' | 'study';

const THEME: Record<
  ThemeId,
  { label: string; banner: string; eyebrow: string; icon: LucideIcon; steps: [LucideIcon, LucideIcon] }
> = {
  sleep: {
    label: 'Sleep behaviour',
    banner: 'bg-[#eef0fa]',
    eyebrow: 'text-[#5b6bb5]',
    icon: Moon,
    steps: [Moon, Clock],
  },
  social: {
    label: 'Social behaviour',
    banner: 'bg-[#f8f3ea]',
    eyebrow: 'text-[#b08a4f]',
    icon: MessageCircle,
    steps: [MessageCircle, Users],
  },
  study: {
    label: 'Academic behaviour',
    banner: 'bg-[#e7f6f2]',
    eyebrow: 'text-primary-300',
    icon: ListChecks,
    steps: [ListChecks, Timer],
  },
};

function sourceHref(url?: string) {
  if (!url) return '';
  try {
    const parsed = new URL(url);
    return parsed.protocol === 'https:' || parsed.protocol === 'http:' ? parsed.href : '';
  } catch {
    return '';
  }
}

function themeFor(card: SuggestionCard): ThemeId {
  const key = card.indicator ?? '';
  if (['routine', 'sleep_quality', 'recovery', 'sleep_sacrifice'].includes(key)) return 'sleep';
  if (key === 'avoidance' || (card.tipTitle ?? '').startsWith('Break It')) return 'study';
  if ((card.tipTitle ?? '').startsWith('Make Sleep')) return 'sleep';
  return 'social';
}

function scoreFor(groups: BehaviourGroup[], key?: string) {
  if (!key) return undefined;
  for (const group of groups) {
    const hit = group.indicators.find((indicator) => indicator.key === key);
    if (hit) return hit.score;
  }
  return undefined;
}

function TakeawayCard({
  card,
  index,
  total,
  score,
  onPrev,
  onNext,
  quiet = false,
}: {
  card: SuggestionCard;
  index: number;
  total: number;
  score?: number;
  onPrev: () => void;
  onNext: () => void;
  quiet?: boolean;
}) {
  const theme = THEME[themeFor(card)];
  const Icon = theme.icon;
  const actions = (card.tipActions ?? '').split('\n').map((line) => line.trim()).filter(Boolean);
  const href = sourceHref(card.referenceUrl);
  const several = total > 1;

  return (
    <div className="rounded-3xl bg-white px-5 py-4 text-left shadow-sm">
      <div className="flex items-start justify-between gap-3">
        <h2 className="text-xl font-bold text-black">
          <span className={theme.eyebrow}>{card.indicatorLabel || theme.label}</span> needs attention
        </h2>
        {several ? (
          <span className="pt-1 text-sm text-black/45 tabular-nums">
            {index + 1} / {total}
          </span>
        ) : null}
      </div>
      <div className="mt-3 h-1 overflow-hidden rounded-full bg-black/10">
        <div
          className="h-full rounded-full bg-[#2f9d8a]"
          style={{ width: `${((index + 1) / total) * 100}%` }}
        />
      </div>

      <div className={`mt-4 flex items-center gap-4 rounded-2xl px-4 py-4 ${theme.banner}`}>
        <div className="flex size-14 shrink-0 items-center justify-center rounded-full bg-white/80">
          <Icon className={`size-7 ${theme.eyebrow}`} aria-hidden />
        </div>
        <div>
          <p className={`text-xs font-semibold tracking-wide uppercase ${theme.eyebrow}`}>{theme.label}</p>
          {card.tipTitle ? <p className="text-lg font-bold leading-tight">{card.tipTitle}</p> : null}
          {score != null ? (
            <p className="text-sm text-black/55">{score.toFixed(1)} / 10 in this play</p>
          ) : null}
        </div>
      </div>

      {card.tipText ? <p className="mt-4 text-sm leading-relaxed text-black/70">{card.tipText}</p> : null}

      {actions.length > 0 ? (
        <div className="mt-4">
          <p className="text-base font-bold">Small steps you can try</p>
          <ul className="mt-2 space-y-2">
            {actions.map((action, actionIndex) => {
              const StepIcon = theme.steps[Math.min(actionIndex, 1)];
              return (
                <li key={action} className="flex items-center gap-3 rounded-xl bg-[#f3f4f6] px-3 py-3 text-sm">
                  <span className="flex size-7 shrink-0 items-center justify-center text-black/45">
                    <StepIcon className="size-4" aria-hidden />
                  </span>
                  {action}
                </li>
              );
            })}
          </ul>
        </div>
      ) : null}

      <div className="mt-4 flex items-center justify-between gap-3">
        {href ? (
          <a
            href={href}
            target="_blank"
            rel="noreferrer"
            title={card.referenceName}
            className="inline-flex items-center gap-1.5 text-sm text-[#3d6f66] underline"
          >
            <BookOpen className="size-4" aria-hidden />
            Learn more & references
          </a>
        ) : (
          <span />
        )}
        {several && !quiet ? (
          <div className="flex gap-2">
            <button
              type="button"
              aria-label="Previous suggestion"
              disabled={index === 0}
              onClick={onPrev}
              className="flex size-9 items-center justify-center rounded-full border border-black/15 bg-white disabled:opacity-30"
            >
              <ChevronLeft className="size-4" aria-hidden />
            </button>
            <button
              type="button"
              aria-label="Next suggestion"
              disabled={index >= total - 1}
              onClick={onNext}
              className="flex size-9 items-center justify-center rounded-full border border-black/15 bg-white disabled:opacity-30"
            >
              <ChevronRight className="size-4" aria-hidden />
            </button>
          </div>
        ) : null}
      </div>

      {several ? (
        <div className="mt-3 flex justify-center gap-1.5">
          {Array.from({ length: total }, (_, dot) => (
            <span
              key={dot}
              className={
                dot === index ? 'h-1.5 w-6 rounded-full bg-[#2f9d8a]' : 'size-1.5 rounded-full bg-black/20'
              }
            />
          ))}
        </div>
      ) : null}
    </div>
  );
}

const INSIGHT: Record<string, { icon: LucideIcon; cover?: string; card: string; selected: string; iconClass: string; banner: string; bar: string; blurb: string }> = {
  academic: {
    icon: BookOpen,
    cover: '/images/assignment-deadline/img_cover_assignment_deadline.png',
    card: 'bg-[#f3f7f4]',
    selected: 'border-[#3d8b74] bg-[#f3f7f4]',
    iconClass: 'text-[#3d8b74]',
    banner: 'bg-[#e7f4ef]',
    bar: 'bg-[#3d8b74]',
    blurb: 'Explore your choices around study and deadlines.',
  },
  sleep: {
    icon: Moon,
    cover: '/images/sleep-decision/img_cover_sleep_decision.png',
    card: 'bg-[#f4f5fb]',
    selected: 'border-[#5b6bb5] bg-[#eef0fa]',
    iconClass: 'text-[#5b6bb5]',
    banner: 'bg-[#eef0fa]',
    bar: 'bg-[#5b6bb5]',
    blurb: 'Explore your choices around sleep and daily routines.',
  },
  social: {
    icon: Users,
    cover: '/images/social-interaction/img_cover_social_interaction.png',
    card: 'bg-[#f8f5ef]',
    selected: 'border-[#b08a4f] bg-[#f8f3ea]',
    iconClass: 'text-[#b08a4f]',
    banner: 'bg-[#f8f3ea]',
    bar: 'bg-[#b08a4f]',
    blurb: 'Explore your choices around contact and support.',
  },
};

function DistributionModal({
  groups,
  onClose,
}: {
  groups: BehaviourGroup[];
  onClose: () => void;
}) {
  const [selectedId, setSelectedId] = useState(groups[0]?.id ?? '');
  const selected = groups.find((group) => group.id === selectedId) ?? groups[0];
  const look = INSIGHT[selected?.id ?? ''] ?? INSIGHT.academic;

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if (event.key === 'Escape') onClose();
    }
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [onClose]);

  if (!selected) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4" role="dialog" aria-modal="true" aria-labelledby="score-title">
      <button type="button" aria-label="Close scores" className="absolute inset-0 bg-black/45" onClick={onClose} />
      <div className="relative z-10 max-h-[90vh] w-full max-w-xl overflow-auto rounded-3xl border border-black/10 bg-white p-5 text-left shadow-sm">
        <div className="flex items-start gap-3">
          <span className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-[#e7f4ef] text-[#3d8b74]">
            <ChartColumn className="size-5" aria-hidden />
          </span>
          <div>
            <h2 id="score-title" className="text-lg font-bold text-[#245c4c]">Your Play Insights</h2>
            <p className="text-sm text-black/55">Reflect on your choices throughout the game.</p>
          </div>
        </div>

        <p className="mt-4 flex gap-2 rounded-xl bg-[#f4f5f6] px-3 py-2 text-sm text-black/60">
          <Info className="mt-0.5 size-4 shrink-0" aria-hidden />
          These scores reflect choices made during this play session, not an assessment of your mental health.
        </p>

        <div className="mt-4 grid grid-cols-3 gap-2">
          {groups.map((group) => {
            const theme = INSIGHT[group.id] ?? INSIGHT.academic;
            const Icon = theme.icon;
            const active = group.id === selected.id;
            const count = group.indicators.length;
            return (
              <button
                key={group.id}
                type="button"
                onClick={() => setSelectedId(group.id)}
                className={[
                  'rounded-2xl border px-2 py-3 text-center',
                  active ? theme.selected : `border-transparent ${theme.card}`,
                ].join(' ')}
              >
                {theme.cover ? (
                  <img src={theme.cover} alt="" className="mx-auto h-16 w-24 rounded-lg object-cover" />
                ) : (
                  <Icon className={['mx-auto size-5', theme.iconClass].join(' ')} aria-hidden />
                )}
                <span className="mt-1 block text-sm font-semibold">{group.label.replace(' behaviour', '')}</span>
                <span className="block text-xs text-black/50">
                  {count} indicator{count === 1 ? '' : 's'}
                </span>
              </button>
            );
          })}
        </div>

        <div className={['mt-4 rounded-2xl px-4 py-3', look.banner].join(' ')}>
          <p className="font-bold">{selected.label.replace('behaviour', 'Behaviour')}</p>
          <p className="text-sm text-black/60">{look.blurb}</p>
        </div>

        <div className="mt-4 flex items-baseline justify-between">
          <p className="text-sm font-bold">Behavioural Indicators</p>
          <p className="text-xs text-black/45">Score out of 10</p>
        </div>
        <ul className="mt-3 space-y-3">
          {selected.indicators.map((indicator) => (
            <li key={indicator.key}>
              <div className="flex justify-between text-sm">
                <span>{indicator.label}</span>
                <span className="tabular-nums text-black/70">{indicator.score.toFixed(1)} / 10</span>
              </div>
              <div className="mt-1 h-2 overflow-hidden rounded-full bg-[#eceff1]">
                <div
                  className={['h-full rounded-full', look.bar].join(' ')}
                  style={{ width: `${Math.min(100, (indicator.score / 10) * 100)}%` }}
                />
              </div>
            </li>
          ))}
        </ul>
        <div className="mt-1 flex justify-between text-xs text-black/40">
          <span>0</span>
          <span>5</span>
          <span>10</span>
        </div>

        <div className="mt-5 flex justify-end">
          <Button label="See suggestions" onClick={onClose} />
        </div>
      </div>
    </div>
  );
}

const PRINT_CSS = `
@media print {
  @page { size: A4; margin: 12mm; }
  html, body, main {
    background: #a6d6d1 !important;
    print-color-adjust: exact;
    -webkit-print-color-adjust: exact;
  }
  main { min-height: 0 !important; height: auto !important; padding: 0 !important; }
  .mq-screen { display: none !important; }
  .mq-print, .mq-print * { print-color-adjust: exact; -webkit-print-color-adjust: exact; }
  .mq-print {
    display: block !important;
    position: static !important;
    visibility: visible !important;
    height: auto !important;
    overflow: visible !important;
    zoom: 0.8;
  }
}
.mq-print {
  position: absolute;
  width: 100%;
  height: 0;
  overflow: hidden;
  visibility: hidden;
  pointer-events: none;
}
`;

function ScoreSheet({ groups }: { groups: BehaviourGroup[] }) {
  return (
    <section className="rounded-3xl border border-black/10 bg-white p-5 text-left shadow-sm">
      <div className="flex items-start gap-3">
        <span className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-[#e7f4ef] text-[#3d8b74]">
          <ChartColumn className="size-5" aria-hidden />
        </span>
        <div>
          <h2 className="text-lg font-bold text-[#245c4c]">Your Play Insights</h2>
          <p className="text-sm text-black/55">Reflect on your choices throughout the game.</p>
        </div>
      </div>
      <p className="mt-4 flex gap-2 rounded-xl bg-[#f4f5f6] px-3 py-2 text-sm text-black/60">
        <Info className="mt-0.5 size-4 shrink-0" aria-hidden />
        These scores reflect choices made during this play session, not an assessment of your mental health.
      </p>
      <div className="mt-4 grid grid-cols-3 gap-2">
        {groups.map((group) => {
          const theme = INSIGHT[group.id] ?? INSIGHT.academic;
          const Icon = theme.icon;
          const count = group.indicators.length;
          return (
            <div key={group.id} className={['rounded-2xl border px-2 py-3 text-center', theme.selected].join(' ')}>
              {theme.cover ? (
                <img src={theme.cover} alt="" className="mx-auto h-16 w-24 rounded-lg object-cover" />
              ) : (
                <Icon className={['mx-auto size-5', theme.iconClass].join(' ')} aria-hidden />
              )}
              <span className="mt-1 block text-sm font-semibold">{group.label.replace(' behaviour', '')}</span>
              <span className="block text-xs text-black/50">
                {count} indicator{count === 1 ? '' : 's'}
              </span>
            </div>
          );
        })}
      </div>
      {groups.map((group) => {
        const look = INSIGHT[group.id] ?? INSIGHT.academic;
        return (
          <div key={group.id} className="mt-4">
            <div className={['rounded-2xl px-4 py-3', look.banner].join(' ')}>
              <p className="font-bold">{group.label.replace('behaviour', 'Behaviour')}</p>
              <p className="text-sm text-black/60">{look.blurb}</p>
            </div>
            <div className="mt-3 flex items-baseline justify-between">
              <p className="text-sm font-bold">Behavioural Indicators</p>
              <p className="text-xs text-black/45">Score out of 10</p>
            </div>
            <ul className="mt-2 space-y-2">
              {group.indicators.map((indicator) => (
                <li key={indicator.key}>
                  <div className="flex justify-between text-sm">
                    <span>{indicator.label}</span>
                    <span className="tabular-nums text-black/70">{indicator.score.toFixed(1)} / 10</span>
                  </div>
                  <div className="mt-1 h-2 overflow-hidden rounded-full bg-[#eceff1]">
                    <div
                      className={['h-full rounded-full', look.bar].join(' ')}
                      style={{ width: `${Math.min(100, (indicator.score / 10) * 100)}%` }}
                    />
                  </div>
                </li>
              ))}
            </ul>
            <div className="mt-1 flex justify-between text-xs text-black/40">
              <span>0</span>
              <span>5</span>
              <span>10</span>
            </div>
          </div>
        );
      })}
    </section>
  );
}

function PrintReport({ groups, cards }: { groups: BehaviourGroup[]; cards: SuggestionCard[] }) {
  if (groups.length === 0 && cards.length === 0) return null;
  return (
    <div className="mq-print" aria-hidden>
      {groups.length > 0 ? <ScoreSheet groups={groups} /> : null}
      {cards.map((card, cardIndex) => (
        <section key={`${card.indicator ?? 'tip'}-${cardIndex}`} className={groups.length > 0 || cardIndex > 0 ? 'break-before-page' : 'mt-0'}>
          <TakeawayCard
            card={card}
            index={cardIndex}
            total={cards.length}
            score={scoreFor(groups, card.indicator)}
            onPrev={() => {}}
            onNext={() => {}}
            quiet
          />
        </section>
      ))}
    </div>
  );
}

function downloadReport() {
  const previous = document.title;
  document.title = 'MindQuest play insights';
  window.addEventListener('afterprint', function restore() {
    document.title = previous;
    window.removeEventListener('afterprint', restore);
  });
  window.print();
}

export default function ResultsPage() {
  const navigate = useNavigate();
  const { setSessionData, setSelectedScenario } = useGame();
  const [cards, setCards] = useState<SuggestionCard[]>([]);
  const [groups, setGroups] = useState<BehaviourGroup[]>([]);
  const [showScores, setShowScores] = useState(false);
  const [index, setIndex] = useState(0);
  const [status, setStatus] = useState<'loading' | 'missing' | 'error' | 'ready'>('loading');
  const [loadError, setLoadError] = useState('');

  useEffect(() => {
    let active = true;
    void getPersonalizedTips()
      .then((result) => {
        if (!active) return;
        if (!result) {
          setStatus('missing');
          return;
        }
        const next = result.rows?.length
          ? result.rows
          : result.tips.map((tipText) => ({ tipText }));
        setCards(next);
        const behaviours = result.behaviours ?? [];
        setGroups(behaviours);
        setShowScores(behaviours.length > 0);
        setStatus('ready');
      })
      .catch((err: unknown) => {
        if (!active) return;
        const raw = err instanceof Error ? err.message : 'Could not load your results.';
        setLoadError(
          raw === 'Failed to fetch'
            ? 'Could not reach the server. Start the backend, then try again.'
            : raw,
        );
        setStatus('error');
      });
    return () => {
      active = false;
    };
  }, []);

  function handleBackToScenarios() {
    setSessionData(null);
    setSelectedScenario(null);
    navigate('/scenarios');
  }

  return (
    <PageShell maxWidth="lg">
      <style>{PRINT_CSS}</style>
      <PrintReport groups={groups} cards={cards} />
      <div className="mq-screen text-center">
        {showScores ? <DistributionModal groups={groups} onClose={() => setShowScores(false)} /> : null}
        {!showScores && cards.length > 0 ? (
          <div className="mb-4">
            {groups.length > 0 ? (
              <div className="mb-2 flex justify-end gap-4">
                <button
                  type="button"
                  onClick={downloadReport}
                  className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#245c4c]"
                >
                  <Download className="size-4" aria-hidden />
                  Download
                </button>
                <button
                  type="button"
                  onClick={() => setShowScores(true)}
                  className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#245c4c]"
                >
                  <ChartColumn className="size-4" aria-hidden />
                  View scores
                </button>
              </div>
            ) : null}
            <TakeawayCard
              card={cards[index]}
              index={index}
              total={cards.length}
              score={scoreFor(groups, cards[index].indicator)}
              onPrev={() => setIndex((current) => current - 1)}
              onNext={() => setIndex((current) => current + 1)}
            />
          </div>
        ) : null}
        {status === 'loading' ? <p className="mb-8 text-xl">Loading your results…</p> : null}
        {status === 'missing' ? (
          <p className="mb-8 text-xl">Finish a play to see your scores and suggestions.</p>
        ) : null}
        {status === 'error' ? <p className="mb-8 text-xl">{loadError}</p> : null}
        {status === 'ready' && !showScores && cards.length === 0 && groups.length === 0 ? (
          <p className="mb-8 text-xl">This play has no scores or suggestions to show.</p>
        ) : null}
        <div className="flex items-center justify-between">
          <Button label="Back to Scenarios" icon={<ArrowLeft className="size-5" aria-hidden />} onClick={handleBackToScenarios} />
          {status === 'missing' ? null : (
            <Button label="Done" endIcon={<ArrowRight className="size-5" aria-hidden />} onClick={() => navigate('/done')} />
          )}
        </div>
      </div>
    </PageShell>
  );
}
