import type { ReactNode } from "react"

type QueryStatusProps = {
  loading: boolean
  error: string | null
  empty?: boolean
  emptyText?: string
  children: ReactNode
}

export function QueryStatus({
  loading,
  error,
  empty = false,
  emptyText = "No sessions yet. ",
  children,
}: QueryStatusProps) {
  if (loading) {
    return (
      <div className="flex min-h-40 items-center justify-center">
        <p className="text-center text-sm text-muted-foreground">Loading…</p>
      </div>
    )
  }
  if (error) return <p className="text-sm text-destructive">{error}</p>
  if (empty) {
    return (
      <div className="flex min-h-40 items-center justify-center">
        <p className="text-center text-sm text-muted-foreground">{emptyText}</p>
      </div>
    )
  }
  return children
}
