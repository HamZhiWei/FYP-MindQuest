import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts"

const SERIES = ["#c26a3a", "#2f9e6b", "#3d6f8a", "#d4a017", "#d4534a"]
const BAND_COLOR: Record<string, string> = {
  LOW: "#2f9e6b",
  MODERATE: "#d4a017",
  HIGH: "#d4534a",
}

type BarRow = { label: string; value: number }

export function HourHistogram({
  hours,
}: {
  hours: { hour: number; count: number }[]
}) {
  const counts = Array.from({ length: 24 }, () => 0)
  for (const row of hours) {
    if (row.hour >= 0 && row.hour <= 23) counts[row.hour] += row.count
  }
  const rows = counts.map((value, hour) => ({
    label: `${String(hour).padStart(2, "0")}:00`,
    value,
  }))

  return (
    <div className="h-80 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={rows} barCategoryGap={2} margin={{ left: 0, right: 8, top: 8, bottom: 8 }}>
          <CartesianGrid vertical={false} strokeDasharray="3 3" />
          <XAxis
            dataKey="label"
            interval={0}
            tick={{ fontSize: 11 }}
            angle={-50}
            textAnchor="end"
            height={72}
          />
          <YAxis allowDecimals={false} width={40} />
          <Tooltip />
          <Bar dataKey="value" name="Count" fill={SERIES[0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}

export function PssScatter({
  points,
}: {
  points: { pss: number; composite: number }[]
}) {
  return (
    <div className="h-80 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <ScatterChart margin={{ left: 8, right: 16, top: 8, bottom: 8 }}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis
            type="number"
            dataKey="pss"
            name="PSS-10"
            domain={[0, 40]}
            ticks={[0, 10, 20, 30, 40]}
          />
          <YAxis
            type="number"
            dataKey="composite"
            name="Journey score"
            domain={[0, 10]}
            width={40}
          />
          <Tooltip />
          <Scatter data={points} fill={SERIES[0]} />
        </ScatterChart>
      </ResponsiveContainer>
    </div>
  )
}

export function CountBars({
  rows,
  valueName = "Count",
  domain,
}: {
  rows: BarRow[]
  valueName?: string
  domain?: [number, number]
}) {
  return (
    <div className="h-64">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={rows} layout="vertical" margin={{ left: 8, right: 16 }}>
          <CartesianGrid horizontal={false} strokeDasharray="3 3" />
          <XAxis type="number" allowDecimals={false} domain={domain} />
          <YAxis type="category" dataKey="label" width={128} tick={{ fontSize: 12 }} interval={0} />
          <Tooltip />
          <Bar dataKey="value" name={valueName} fill={SERIES[0]} radius={4} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}

export function RiskDonut({ bands }: { bands: { band: string; count: number }[] }) {
  const rows = bands.filter((band) => band.count > 0)
  return (
    <div className="h-64">
      <ResponsiveContainer width="100%" height="100%">
        <PieChart>
          <Pie data={rows} dataKey="count" nameKey="band" innerRadius={52} outerRadius={80}>
            {rows.map((band) => (
              <Cell key={band.band} fill={BAND_COLOR[band.band] ?? SERIES[2]} />
            ))}
          </Pie>
          <Tooltip />
          <Legend />
        </PieChart>
      </ResponsiveContainer>
    </div>
  )
}

const SLICE_COLOR: Record<string, string> = {
  Male: "#3d6f8a",
  Female: "#c26a3a",
  "Non-binary": "#2f9e6b",
  "Prefer not to say": "#8a8a8a",
  PASUM: "#d4a017",
  Diploma: "#7a5ea7",
  Undergraduate: "#3d6f8a",
  Postgraduate: "#2f9e6b",
  Unknown: "#8a8a8a",
}

export function CountDonut({ rows }: { rows: { name: string; count: number }[] }) {
  const slices = rows.filter((row) => row.count > 0)
  const total = slices.reduce((sum, row) => sum + row.count, 0)
  if (slices.length === 0 || total === 0) {
    return <p className="text-sm text-muted-foreground">No profiles yet.</p>
  }
  return (
    <div className="h-64">
      <ResponsiveContainer width="100%" height="100%">
        <PieChart>
          <Pie data={slices} dataKey="count" nameKey="name" innerRadius={52} outerRadius={80}>
            {slices.map((row, index) => (
              <Cell key={row.name} fill={SLICE_COLOR[row.name] ?? SERIES[index % SERIES.length]} />
            ))}
          </Pie>
          <Tooltip
            formatter={(value, name) => {
              const count = Number(value) || 0
              const percent = total ? Math.round((count / total) * 100) : 0
              return [`${count} (${percent}%)`, name]
            }}
          />
          <Legend />
        </PieChart>
      </ResponsiveContainer>
    </div>
  )
}

function ColumnTick({
  x = 0,
  y = 0,
  payload,
}: {
  x?: number
  y?: number
  payload?: { value?: string }
}) {
  const lines = String(payload?.value ?? "").split("\n")
  return (
    <text x={x} y={y} textAnchor="middle" className="fill-muted-foreground" fontSize={11}>
      {lines.map((line, index) => (
        <tspan key={`${line}-${index}`} x={x} dy={14}>
          {line}
        </tspan>
      ))}
    </text>
  )
}

export function CountColumns({ rows }: { rows: BarRow[] }) {
  const lines = Math.max(1, ...rows.map((row) => row.label.split("\n").length))
  return (
    <div className="h-80 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={rows} margin={{ left: 0, right: 8, top: 8, bottom: 4 }}>
          <CartesianGrid vertical={false} strokeDasharray="3 3" />
          <XAxis dataKey="label" interval={0} tick={ColumnTick} height={lines * 14 + 12} />
          <YAxis allowDecimals={false} width={40} />
          <Tooltip labelFormatter={(label) => String(label).split("\n").join(" · ")} />
          <Bar dataKey="value" name="Count" fill={SERIES[0]} radius={4} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}
