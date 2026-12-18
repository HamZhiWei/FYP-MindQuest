import { getScenario } from "@/api/client"
import { CountBars, CountColumns, HourHistogram } from "@/components/charts/Charts"
import { useSemesterFilter } from "@/components/layout/SemesterFilter"
import { ContentCard } from "@/components/content/ContentCard"
import { QueryStatus } from "@/components/data/QueryStatus"
import { useApiQuery } from "@/hooks/useApiQuery"

function durationTick(label: string) {
  if (label === "Under 4") return "Under\n4 h"
  if (label === "Over 12") return "Over\n12 h"
  return label
}

export function SleepPage() {
  const { semesterId, educationCategory, faculty } = useSemesterFilter()
  const query = useApiQuery(
    () => getScenario("sleep-decisions", { semesterId, educationCategory, faculty }),
    [semesterId, educationCategory, faculty],
  )
  const data = query.data

  return (
    <QueryStatus loading={query.loading} error={query.error} empty={data?.sessions === 0}>
      {data ? (
        <div className="grid gap-4">
          <ContentCard title="Bedtime" description="Count by hour across the full day, 00:00–23:00.">
            {data.bedtime.every((hour) => hour.count === 0) ? (
              <p className="text-sm text-muted-foreground">No bedtime choices yet.</p>
            ) : (
              <HourHistogram hours={data.bedtime} />
            )}
          </ContentCard>
          <ContentCard title="Wake time" description="Count by hour across the full day, 00:00–23:00.">
            {data.wake.every((hour) => hour.count === 0) ? (
              <p className="text-sm text-muted-foreground">No wake choices yet.</p>
            ) : (
              <HourHistogram hours={data.wake} />
            )}
          </ContentCard>
          <div className="grid gap-4 lg:grid-cols-2">
            <ContentCard
              title="Hours slept"
              description="Wake time minus bedtime. One count per scored play."
            >
              {(data.duration ?? []).every((row) => row.count === 0) ? (
                <p className="text-sm text-muted-foreground">No sleep times yet.</p>
              ) : (
                <CountColumns
                  rows={(data.duration ?? []).map((row) => ({
                    label: durationTick(row.label),
                    value: row.count,
                  }))}
                />
              )}
            </ContentCard>
            <ContentCard title="Indicators" description="Mean score from 0 to 10. Higher means more strain.">
              {data.indicators.every((indicator) => indicator.avg == null) ? (
                <p className="text-sm text-muted-foreground">No scores yet.</p>
              ) : (
                <CountBars
                  valueName="Mean"
                  domain={[0, 10]}
                  rows={data.indicators.flatMap((indicator) =>
                    indicator.avg == null ? [] : [{ label: indicator.label, value: indicator.avg }],
                  )}
                />
              )}
            </ContentCard>
          </div>
        </div>
      ) : null}
    </QueryStatus>
  )
}
