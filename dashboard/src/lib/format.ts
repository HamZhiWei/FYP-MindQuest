const SCENARIO_LABELS: Record<string, string> = {
  "assignment-deadline": "Assignment",
  "sleep-decisions": "Sleep",
  "social-interaction": "Social",
}

export function scenarioLabel(scenarioId: string) {
  return SCENARIO_LABELS[scenarioId] ?? scenarioId
}

export function formatWhen(value: string | null | undefined) {
  if (!value) return "—"
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return date.toLocaleString()
}

export function formatNumber(value: number | null | undefined, digits = 1) {
  if (value == null) return "—"
  return value.toFixed(digits)
}
