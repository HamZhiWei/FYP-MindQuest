import { useEffect, useState } from "react"
import { getSession, getSessions } from "@/api/client"
import { useSemesterFilter } from "@/components/layout/SemesterFilter"
import { ContentCard } from "@/components/content/ContentCard"
import { Pager } from "@/components/data/Pager"
import { QueryStatus } from "@/components/data/QueryStatus"
import { RiskBadge } from "@/components/data/RiskBadge"
import { useApiQuery } from "@/hooks/useApiQuery"
import { formatNumber, formatWhen, scenarioLabel } from "@/lib/format"

export function SessionsPage() {
  const [page, setPage] = useState(1)
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const { semesterId, educationCategory, faculty } = useSemesterFilter()
  useEffect(() => {
    setPage(1)
  }, [semesterId, educationCategory, faculty])
  const list = useApiQuery(
    () => getSessions(page, { semesterId, educationCategory, faculty }),
    [page, semesterId, educationCategory, faculty],
  )
  const detail = useApiQuery(
    () => (selectedId ? getSession(selectedId) : Promise.resolve(null)),
    [selectedId],
  )

  return (
    <div className="grid gap-4">
      <ContentCard title="Sessions" description="From latest to oldest record">
        <QueryStatus
          loading={list.loading}
          error={list.error}
          empty={list.data?.total === 0}
        >
          {list.data ? (
            <>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="text-muted-foreground">
                    <tr className="border-b">
                      {["Scenario", "Order", "Completed", "Decisions", "Risk", "Composite", "Flagged", "Submitted"].map((column) => (
                        <th key={column} className="px-2 py-2 font-medium whitespace-nowrap">
                          {column}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {list.data.sessions.map((session) => (
                      <tr
                        key={session.id}
                        className="cursor-pointer border-b last:border-0 hover:bg-muted/50"
                        onClick={() => setSelectedId(session.id)}
                      >
                        <td className="px-2 py-2">{scenarioLabel(session.scenarioId)}</td>
                        <td className="px-2 py-2 tabular-nums">{session.playthroughOrder ?? "—"}</td>
                        <td className="px-2 py-2">{session.completed ? "Yes" : "No"}</td>
                        <td className="px-2 py-2 tabular-nums">{session.totalDecisionsMade}</td>
                        <td className="px-2 py-2"><RiskBadge band={session.riskBand} /></td>
                        <td className="px-2 py-2 tabular-nums">{formatNumber(session.compositeIndex, 1)}</td>
                        <td className="px-2 py-2">{session.flaggedAsInvalid ? "Yes" : "No"}</td>
                        <td className="px-2 py-2 whitespace-nowrap">{formatWhen(session.submittedAt)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <Pager
                page={list.data.page}
                pages={list.data.pages}
                total={list.data.total}
                onPage={setPage}
              />
            </>
          ) : null}
        </QueryStatus>
      </ContentCard>

      {selectedId ? (
        <ContentCard title="Decisions" description="Click another row to switch sessions.">
          <QueryStatus loading={detail.loading} error={detail.error} empty={!detail.data}>
            {detail.data ? (
              <table className="w-full text-left text-sm">
                <thead className="text-muted-foreground">
                  <tr className="border-b">
                    <th className="py-2 font-medium">Node</th>
                    <th className="py-2 font-medium">Choice</th>
                    <th className="py-2 text-right font-medium">Reaction time</th>
                  </tr>
                </thead>
                <tbody>
                  {detail.data.decisions.map((decision) => (
                    <tr key={`${decision.nodeId}-${decision.choiceKey}`} className="border-b last:border-0">
                      <td className="py-2">{decision.nodeId}</td>
                      <td className="py-2">{decision.choiceKey}</td>
                      <td className="py-2 text-right tabular-nums">{decision.reactionTimeMs} ms</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : null}
          </QueryStatus>
        </ContentCard>
      ) : null}
    </div>
  )
}
