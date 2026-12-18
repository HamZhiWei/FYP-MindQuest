import { getOverview } from "@/api/client"
import { CountBars, RiskDonut } from "@/components/charts/Charts"
import { useSemesterFilter } from "@/components/layout/SemesterFilter"
import { ContentCard } from "@/components/content/ContentCard"
import { QueryStatus } from "@/components/data/QueryStatus"
import { useApiQuery } from "@/hooks/useApiQuery"

function Metric({ label, value }: { label: string; value: number }) {
  return (
    <ContentCard title={label}>
      <p className="text-3xl font-semibold tabular-nums">{value}</p>
    </ContentCard>
  )
}

export function OverviewPage() {
  const { semesterId, educationCategory, faculty } = useSemesterFilter()
  const query = useApiQuery(
    () => getOverview({ semesterId, educationCategory, faculty }),
    [semesterId, educationCategory, faculty],
  )
  const data = query.data
  const weekRows = (data?.weeks ?? []).filter((week) => week.avg != null)
  const weeksTagged = (data?.weeks ?? []).some((week) => week.sessions > 0)
  const hasScores = (data?.riskBands.reduce((sum, band) => sum + band.count, 0) ?? 0) > 0

  return (
    <QueryStatus loading={query.loading} error={query.error} empty={data?.sessions === 0}>
      {data ? (
        <div className="grid gap-4">
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <Metric label="Participants" value={data.participants} />
            <Metric label="Scenario sessions" value={data.sessions} />
            <Metric label="Playthroughs" value={data.playthroughs} />
            <Metric label="Flagged sessions" value={data.flagged} />
          </div>
          <div className="grid gap-4 lg:grid-cols-2">
            <ContentCard title="Risk bands" description="One band per scored scenario session.">
              {hasScores ? <RiskDonut bands={data.riskBands} /> : <p className="text-sm text-muted-foreground">No scores yet.</p>}
            </ContentCard>
            <ContentCard title="Completion" description="Playthroughs that finished each scenario.">
              <CountBars
                rows={data.funnel.map((step) => ({ label: step.label, value: step.count }))}
              />
            </ContentCard>
            <ContentCard title="Scenario composites" description="Mean composite score, 0 to 10.">
              {data.scenarioComposites.every((row) => row.avg == null) ? (
                <p className="text-sm text-muted-foreground">No scores yet.</p>
              ) : (
                <CountBars
                  valueName="Mean"
                  domain={[0, 10]}
                  rows={data.scenarioComposites.flatMap((row) =>
                    row.avg == null ? [] : [{ label: row.label, value: row.avg }],
                  )}
                />
              )}
            </ContentCard>
            <ContentCard title="By week" description="Mean composite for sessions tagged to each teaching week.">
              {weekRows.length === 0 ? (
                <p className="text-sm text-muted-foreground">
                  {weeksTagged
                    ? "Plays on a week are flagged, so there is no mean yet."
                    : "No sessions are on a week yet. Set the semester dates under Study period, then tag sessions."}
                </p>
              ) : (
                <CountBars
                  valueName="Mean"
                  domain={[0, 10]}
                  rows={weekRows.flatMap((week) =>
                    week.avg == null ? [] : [{ label: week.label, value: week.avg }],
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
