
import type { ScenarioMeta } from '@/types';

interface PlaythroughScenarioCardProps {
  scenario: ScenarioMeta;
  order: number;
}

export default function PlaythroughScenarioCard({
  scenario,
  order,
}: PlaythroughScenarioCardProps) {
  return (
    <div className="flex flex-col">
      <p className="mb-4 rounded-3xl bg-secondary-100 px-4 py-2 text-center text-lg font-bold">
        {scenario.label}
      </p>

      <div className="relative aspect-[4/3] w-full overflow-hidden rounded-xl border border-primary-300/30 bg-primary-100">
        {scenario.image && (
          <img
            src={scenario.image}
            alt={scenario.label}
            className="absolute inset-0 h-full w-full object-cover"
            onError={(e) => {
              e.currentTarget.style.display = 'none';
            }}
          />
        )}
        <div className="absolute left-3 top-3 z-10">
          <span className="rounded-full bg-primary-300 px-3 py-1 text-xs font-semibold text-white shadow">
            {scenario.badge || String(order)}
          </span>
        </div>

      </div>
    </div>
  );
}
