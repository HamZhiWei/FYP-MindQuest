import { cn } from "cn"

const TONE: Record<string, string> = {
  LOW: "bg-emerald-100 text-emerald-800",
  MODERATE: "bg-amber-100 text-amber-900",
  HIGH: "bg-red-100 text-red-800",
}

export function RiskBadge({ band }: { band: string | null }) {
  if (!band) return <span className="text-muted-foreground">—</span>
  return (
    <span className={cn("inline-flex rounded-md px-2 py-0.5 text-xs font-medium", TONE[band])}>
      {band}
    </span>
  )
}
