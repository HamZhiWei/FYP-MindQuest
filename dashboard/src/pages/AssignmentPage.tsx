import { getScenario } from "@/api/client"
import { CountBars } from "@/components/charts/Charts"
import { useSemesterFilter } from "@/components/layout/SemesterFilter"
import { ContentCard } from "@/components/content/ContentCard"
import { QueryStatus } from "@/components/data/QueryStatus"
import { useApiQuery } from "@/hooks/useApiQuery"

export function AssignmentPage() {
  const { semesterId, educationCategory, faculty } = useSemesterFilter()
  const query = useApiQuery(
    () => getScenario("assignment-deadline", { semesterId, educationCategory, faculty }),
    [semesterId, educationCategory, faculty],
  )
  const data = query.data

  return (
    <QueryStatus loading={query.loading} error={query.error} empty={data?.sessions === 0}>
      {data ? (
        <div className="grid gap-4 lg:grid-cols-2">
          <ContentCard title="Start choice" description="How players approach the Week 6 deadline.">
            <CountBars
              rows={data.startChoices.map((choice) => ({ label: choice.label, value: choice.count }))}
            />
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
      ) : null}
    </QueryStatus>
  )
}
