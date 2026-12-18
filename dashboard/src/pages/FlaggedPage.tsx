import { useState } from "react"
import { getFlagged, reviewFlag } from "@/api/client"
import { Button } from "@/components/ui/button"
import { ContentCard } from "@/components/content/ContentCard"
import { QueryStatus } from "@/components/data/QueryStatus"
import { useApiQuery } from "@/hooks/useApiQuery"
import { formatWhen, scenarioLabel } from "@/lib/format"

export function FlaggedPage() {
  const [status, setStatus] = useState<"pending" | "history">("pending")
  const [busyId, setBusyId] = useState<string | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)
  const query = useApiQuery(() => getFlagged(status), [status])

  async function review(sessionId: string, decision: "keep" | "exclude") {
    setBusyId(sessionId)
    setActionError(null)
    try {
      await reviewFlag(sessionId, decision)
      query.reload()
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Review failed")
    } finally {
      setBusyId(null)
    }
  }

  return (
    <ContentCard
      title="Flagged sessions"
      description="Sessions whose average reaction time is under 1500 ms."
    >
      <div className="mb-4 flex gap-2">
        <Button
          type="button"
          size="sm"
          variant={status === "pending" ? "default" : "outline"}
          onClick={() => setStatus("pending")}
        >
          Pending
        </Button>
        <Button
          type="button"
          size="sm"
          variant={status === "history" ? "default" : "outline"}
          onClick={() => setStatus("history")}
        >
          History
        </Button>
      </div>
      {actionError ? <p className="mb-3 text-sm text-destructive">{actionError}</p> : null}
      <QueryStatus
        loading={query.loading}
        error={query.error}
        empty={query.data?.length === 0}
        emptyText={status === "pending" ? "No sessions are waiting for review." : "No reviewed sessions yet."}
      >
        {query.data ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="text-muted-foreground">
                <tr className="border-b">
                  <th className="px-2 py-2 font-medium">Scenario</th>
                  <th className="px-2 py-2 font-medium">Reason</th>
                  <th className="px-2 py-2 font-medium">Avg time</th>
                  <th className="px-2 py-2 font-medium">Flagged</th>
                  <th className="px-2 py-2 font-medium">Review</th>
                </tr>
              </thead>
              <tbody>
                {query.data.map((session) => (
                  <tr key={session.sessionId} className="border-b last:border-0">
                    <td className="px-2 py-2">{scenarioLabel(session.scenarioId)}</td>
                    <td className="px-2 py-2">{session.flagReason || "—"}</td>
                    <td className="px-2 py-2 tabular-nums">
                      {session.avgRtMs == null ? "—" : `${session.avgRtMs} ms`}
                    </td>
                    <td className="px-2 py-2 whitespace-nowrap">{formatWhen(session.flaggedAt)}</td>
                    <td className="px-2 py-2">
                      {status === "pending" ? (
                        <div className="flex gap-2">
                          <Button
                            type="button"
                            size="sm"
                            variant="outline"
                            disabled={busyId === session.sessionId}
                            onClick={() => void review(session.sessionId, "keep")}
                          >
                            Keep
                          </Button>
                          <Button
                            type="button"
                            size="sm"
                            variant="destructive"
                            disabled={busyId === session.sessionId}
                            onClick={() => void review(session.sessionId, "exclude")}
                          >
                            Exclude
                          </Button>
                        </div>
                      ) : (
                        <span>
                          {session.reviewDecision ?? "—"}
                          {session.reviewedBy ? ` · ${session.reviewedBy}` : ""}
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : null}
      </QueryStatus>
    </ContentCard>
  )
}
