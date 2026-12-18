export type RiskBand = "LOW" | "MODERATE" | "HIGH"

export type CountRow = {
  name: string
  count: number
}

export type Demographics = {
  participants: number
  gender: CountRow[]
  educationCategory: CountRow[]
  yearOfStudy: CountRow[]
  faculty: CountRow[]
  programmes: CountRow[]
}

export type PssComparison = {
  n: number
  rho: number | null
  p: number | null
  points: { pss: number; composite: number }[]
}

export type EducationCategory = "PASUM" | "Diploma" | "Undergraduate" | "Postgraduate"

export type Semester = {
  id: string
  name: string
  educationCategory: EducationCategory
  semesterStart: string | null
  semesterEnd: string | null
  midsemStart: string | null
  midsemEnd: string | null
  studyStart: string | null
  studyEnd: string | null
  finalsStart: string | null
  finalsEnd: string | null
  isCurrent: boolean
  createdAt: string | null
}

export type WeekPoint = {
  week: number
  label: string
  sessions: number
  avg: number | null
}

export type Overview = {
  sessions: number
  participants: number
  playthroughs: number
  flagged: number
  riskBands: { band: RiskBand; count: number }[]
  scenarioComposites: {
    scenarioId: string
    label: string
    avg: number | null
    count: number
  }[]
  funnel: { scenarioId: string; label: string; count: number }[]
  weeks: WeekPoint[]
}

export type IndicatorAvg = {
  key: string
  label: string
  avg: number | null
}

export type ScenarioDetail = {
  scenarioId: string
  label: string
  sessions: number
  avgComposite: number | null
  indicators: IndicatorAvg[]
  startChoices: { key: string; label: string; count: number }[]
  bedtime: { hour: number; label: string; count: number }[]
  wake: { hour: number; label: string; count: number }[]
  duration: { label: string; count: number }[]
  likert: { key: string; label: string; counts: Record<"A" | "B" | "C" | "D", number> }[]
}

export type SessionProfile = {
  gender: string | null
  faculty: string | null
  yearOfStudy: number | null
  ageGroup: string | null
  educationCategory: string | null
}

export type SessionRow = {
  id: string
  scenarioId: string
  playthroughId: string | null
  playthroughOrder: number | null
  completed: boolean
  totalDecisionsMade: number
  flaggedAsInvalid: boolean
  flagReason: string | null
  submittedAt: string | null
  riskBand: RiskBand | null
  compositeIndex: number | null
  profile: SessionProfile
}

export type SessionPage = {
  sessions: SessionRow[]
  total: number
  page: number
  pages: number
}

export type DecisionRow = {
  nodeId: string
  choiceKey: string
  reactionTimeMs: number
}

export type SessionDetail = SessionRow & {
  decisions: DecisionRow[]
  wellbeingScore: {
    compositeIndex: number
    riskBand: RiskBand
  } | null
}

export type FlaggedSession = {
  sessionId: string
  scenarioId: string
  flagReason: string | null
  avgRtMs: number | null
  flaggedAt: string | null
  reviewed: boolean
  reviewDecision?: "keep" | "exclude"
  reviewedAt?: string | null
  reviewedBy?: string | null
}

export type AuditPage = {
  entries: {
    id: string
    action: string
    actor: string
    targetTable: string | null
    detail: string
    occurredAt: string
  }[]
  total: number
  page: number
  pages: number
}
