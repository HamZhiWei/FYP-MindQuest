import { useState } from "react"
import { getDemographics, getPssComparison } from "@/api/client"
import { CountDonut, PssScatter } from "@/components/charts/Charts"
import { ContentCard } from "@/components/content/ContentCard"
import { QueryStatus } from "@/components/data/QueryStatus"
import { useSemesterFilter } from "@/components/layout/SemesterFilter"
import { Button } from "@/components/ui/button"
import { useApiQuery } from "@/hooks/useApiQuery"
import type { CountRow } from "@/types/dashboard"

function formatP(value: number | null) {
  if (value == null) return "—"
  if (value < 0.001) return "< 0.001"
  return value.toFixed(3)
}

function CountTable({
  rows,
  label,
}: {
  rows: CountRow[]
  label: string
}) {
  if (rows.length === 0) {
    return <p className="text-sm text-muted-foreground">None in this filter.</p>
  }
  return (
    <table className="w-full text-left text-sm">
      <thead className="text-muted-foreground">
        <tr className="border-b">
          <th className="py-2 font-medium">{label}</th>
          <th className="py-2 text-right font-medium">Participants</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((row) => (
          <tr key={row.name} className="border-b last:border-0">
            <td className="py-2">{row.name}</td>
            <td className="py-2 text-right tabular-nums">{row.count}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

function Profiles() {
  const { semesterId, educationCategory, faculty } = useSemesterFilter()
  const query = useApiQuery(
    () => getDemographics({ semesterId, educationCategory, faculty }),
    [semesterId, educationCategory, faculty],
  )
  const data = query.data

  return (
    <QueryStatus
      loading={query.loading}
      error={query.error}
      empty={data?.participants === 0}
      emptyText="No profiles yet."
    >
      {data ? (
        <div className="grid gap-4">
          <div className="grid gap-4 lg:grid-cols-2">
            <ContentCard title="Gender" description="Distinct participants.">
              <CountDonut rows={data.gender} />
            </ContentCard>
            <ContentCard title="Higher education category" description="Distinct participants.">
              <CountDonut rows={data.educationCategory} />
            </ContentCard>
          </div>
          <div className="grid gap-4 lg:grid-cols-2">
            <ContentCard title="PASUM programmes" description="PASUM participants.">
              <CountTable rows={data.programmes ?? []} label="Programme" />
            </ContentCard>
            <ContentCard title="Faculty" description="Undergraduate participants.">
              <CountTable rows={data.faculty} label="Faculty" />
            </ContentCard>
            <ContentCard
              title="Year of study"
              description="Undergraduate participants. The other levels do not report a year."
            >
              <CountTable rows={data.yearOfStudy} label="Year" />
            </ContentCard>
          </div>
        </div>
      ) : null}
    </QueryStatus>
  )
}

function PssComparison() {
  const { semesterId, educationCategory, faculty } = useSemesterFilter()
  const query = useApiQuery(
    () => getPssComparison({ semesterId, educationCategory, faculty }),
    [semesterId, educationCategory, faculty],
  )
  const data = query.data
  const note =
    data && data.n > 0 && data.n < 3
      ? "Spearman’s ρ needs at least 3 journeys."
      : data && data.n >= 3 && data.rho == null
        ? "These scores do not vary enough to calculate a correlation."
        : null

  return (
    <QueryStatus
      loading={query.loading}
      error={query.error}
      empty={data?.n === 0}
      emptyText="No finished journey with a PSS-10 yet."
    >
      {data ? (
        <ContentCard
          title="PSS-10 and journey score"
          description="Each point is one finished journey. PSS-10 (0–40) is across, the journey score (0–10) is up. Flagged plays are left out."
        >
          <PssScatter points={data.points} />
          <p className="mt-3 text-sm tabular-nums">
            n = {data.n}
            {" · "}
            Spearman ρ = {data.rho == null ? "—" : data.rho.toFixed(2)}
            {" · "}
            p = {formatP(data.p)}
          </p>
          {note ? <p className="mt-1 text-sm text-muted-foreground">{note}</p> : null}
        </ContentCard>
      ) : null}
    </QueryStatus>
  )
}

export function DemographicPage() {
  const [tab, setTab] = useState<"profiles" | "pss">("profiles")

  return (
    <div className="grid gap-4">
      <div className="flex gap-2">
        <Button
          type="button"
          variant={tab === "profiles" ? "default" : "outline"}
          onClick={() => setTab("profiles")}
        >
          Profiles
        </Button>
        <Button
          type="button"
          variant={tab === "pss" ? "default" : "outline"}
          onClick={() => setTab("pss")}
        >
          PSS-10
        </Button>
      </div>
      {tab === "profiles" ? <Profiles /> : <PssComparison />}
    </div>
  )
}
