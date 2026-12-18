import { useState } from "react"
import { getAuditLog } from "@/api/client"
import { ContentCard } from "@/components/content/ContentCard"
import { Pager } from "@/components/data/Pager"
import { QueryStatus } from "@/components/data/QueryStatus"
import { useApiQuery } from "@/hooks/useApiQuery"
import { formatWhen } from "@/lib/format"

export function AuditLogPage() {
  const [page, setPage] = useState(1)
  const query = useApiQuery(() => getAuditLog(page), [page])

  return (
    <ContentCard title="Audit log" description="Staff actions, 20 rows per page.">
      <QueryStatus
        loading={query.loading}
        error={query.error}
        empty={query.data?.total === 0}
        emptyText="No staff actions have been recorded."
      >
        {query.data ? (
          <>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="text-muted-foreground">
                  <tr className="border-b">
                    {["When", "Action", "Actor", "Target", "Detail"].map((column) => (
                      <th key={column} className="px-2 py-2 font-medium">
                        {column}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {query.data.entries.map((entry) => (
                    <tr key={entry.id} className="border-b last:border-0">
                      <td className="px-2 py-2 whitespace-nowrap">{formatWhen(entry.occurredAt)}</td>
                      <td className="px-2 py-2">{entry.action}</td>
                      <td className="px-2 py-2">{entry.actor}</td>
                      <td className="px-2 py-2">{entry.targetTable || "—"}</td>
                      <td className="px-2 py-2 max-w-md truncate">{entry.detail}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Pager
              page={query.data.page}
              pages={query.data.pages}
              total={query.data.total}
              onPage={setPage}
            />
          </>
        ) : null}
      </QueryStatus>
    </ContentCard>
  )
}
