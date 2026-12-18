import keycloak, { logout } from "@/keycloak"
import type {
  AuditPage,
  Demographics,
  FlaggedSession,
  PssComparison,
  Overview,
  ScenarioDetail,
  Semester,
  SessionDetail,
  SessionPage,
} from "@/types/dashboard"

export class ApiError extends Error {
  status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

export type PeriodParams = {
  semesterId: string
  educationCategory?: string
  faculty?: string
}

export function periodQuery({
  semesterId,
  educationCategory = "all",
  faculty = "all",
}: PeriodParams) {
  const params = new URLSearchParams()
  if (semesterId && semesterId !== "all") params.set("semesterId", semesterId)
  if (educationCategory && educationCategory !== "all") {
    params.set("educationCategory", educationCategory)
  }
  if (faculty && faculty !== "all") params.set("faculty", faculty)
  const query = params.toString()
  return query ? `?${query}` : ""
}

async function authHeader(): Promise<Record<string, string>> {
  if (!keycloak.authenticated) return {}
  try {
    await keycloak.updateToken(30)
  } catch {
    await logout()
    throw new ApiError(401, "Session expired")
  }
  return { Authorization: `Bearer ${keycloak.token ?? ""}` }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    ...init,
    headers: {
      Accept: "application/json",
      ...(init?.body ? { "Content-Type": "application/json" } : {}),
      ...(await authHeader()),
      ...init?.headers,
    },
  })
  const raw = await response.text()
  let body: { error?: string } = {}
  try {
    body = raw ? (JSON.parse(raw) as { error?: string }) : {}
  } catch {
    body = {}
  }
  if (!response.ok) {
    const proxyDown = /ECONNREFUSED|proxy error/i.test(raw)
    throw new ApiError(
      response.status,
      body.error ||
        (proxyDown
          ? "API is not running on port 5000. Start the Flask backend."
          : response.statusText),
    )
  }
  return body as T
}

export function getOverview(params: PeriodParams) {
  return request<Overview>(`/api/v1/dashboard/storyline/overview${periodQuery(params)}`)
}

export function getDemographics(params: PeriodParams) {
  return request<Demographics>(`/api/v1/dashboard/storyline/demographics${periodQuery(params)}`)
}

export function getPssComparison(params: PeriodParams) {
  return request<PssComparison>(`/api/v1/dashboard/storyline/pss-comparison${periodQuery(params)}`)
}

export async function downloadSemesterReportPdf(educationCategory: string, semesterId?: string) {
  const params = new URLSearchParams({ educationCategory })
  if (semesterId) params.set("semesterId", semesterId)
  const response = await fetch(`/api/v1/dashboard/storyline/report.pdf?${params}`, {
    headers: {
      ...(await authHeader()),
    },
  })
  if (!response.ok) {
    const body = (await response.json().catch(() => ({}))) as { error?: string }
    throw new ApiError(response.status, body.error || response.statusText)
  }
  const blob = await response.blob()
  const slug = educationCategory.toLowerCase().replace(/[^a-z0-9]+/g, "-")
  const url = URL.createObjectURL(blob)
  const link = document.createElement("a")
  link.href = url
  link.download = `mindquest-${slug}-report.pdf`
  document.body.append(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)
}

export function getScenario(scenarioId: string, params: PeriodParams) {
  return request<ScenarioDetail>(
    `/api/v1/dashboard/storyline/scenarios/${scenarioId}${periodQuery(params)}`,
  )
}

function asSemesterList(body: unknown): Semester[] {
  if (Array.isArray(body)) return body
  if (body && typeof body === "object" && "semesters" in body) {
    const rows = (body as { semesters?: unknown }).semesters
    if (Array.isArray(rows)) return rows
  }
  return []
}

export function getSemesters() {
  return request<unknown>("/api/v1/semesters").then(asSemesterList)
}

export type SemesterListPage = {
  semesters: Semester[]
  page: number
  pages: number
  total: number
  perPage: number
}

export function searchSemesters(params: {
  educationCategory: string
  q?: string
  page: number
  perPage?: number
}) {
  const query = new URLSearchParams({
    educationCategory: params.educationCategory,
    page: String(params.page),
    per_page: String(params.perPage ?? 5),
  })
  const term = params.q?.trim()
  if (term) query.set("q", term)
  return request<SemesterListPage>(`/api/v1/semesters?${query}`).then((body) => ({
    semesters: Array.isArray(body.semesters) ? body.semesters : [],
    page: body.page ?? params.page,
    pages: body.pages ?? 1,
    total: body.total ?? 0,
    perPage: body.perPage ?? params.perPage ?? 5,
  }))
}

export type SemesterCalendarPayload = {
  name: string
  semesterStart: string | null
  semesterEnd: string | null
  midsemStart: string | null
  midsemEnd: string | null
  studyStart: string | null
  studyEnd: string | null
  finalsStart: string | null
  finalsEnd: string | null
}

export function createSemester(
  name: string,
  educationCategory: string = "Undergraduate",
  calendar?: Omit<SemesterCalendarPayload, "name">,
) {
  return request<Semester>("/api/v1/semesters", {
    method: "POST",
    body: JSON.stringify({ name, educationCategory, ...calendar }),
  })
}

export function updateSemester(
  id: string,
  payload: SemesterCalendarPayload,
) {
  return request<Semester>(`/api/v1/semesters/${id}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  })
}

export function setCurrentSemester(id: string) {
  return request<Semester>(`/api/v1/semesters/${id}/current`, { method: "POST" })
}

export function backfillSemester(id: string) {
  return request<{ updated: number }>(`/api/v1/semesters/${id}/backfill`, { method: "POST" })
}

export function getSessions(page: number, period: PeriodParams) {
  const params = new URLSearchParams({
    page: String(page),
    per_page: "20",
  })
  if (period.semesterId && period.semesterId !== "all") {
    params.set("semesterId", period.semesterId)
  }
  if (period.educationCategory && period.educationCategory !== "all") {
    params.set("educationCategory", period.educationCategory)
  }
  if (period.faculty && period.faculty !== "all") {
    params.set("faculty", period.faculty)
  }
  return request<SessionPage>(`/api/v1/dashboard/sessions?${params}`)
}

export function getSession(sessionId: string) {
  return request<SessionDetail>(`/api/v1/dashboard/sessions/${sessionId}`)
}

export function getFlagged(status: "pending" | "history") {
  return request<FlaggedSession[]>(`/api/v1/dashboard/flagged?status=${status}`)
}

export function reviewFlag(sessionId: string, decision: "keep" | "exclude") {
  return request<{ success: boolean }>(`/api/v1/dashboard/flagged/${sessionId}`, {
    method: "PATCH",
    body: JSON.stringify({ decision }),
  })
}

export type PssQuestionConfig = {
  id: number
  label: string
  prompt: string
  reverseScored: boolean
}

export type PssConfig = {
  questions: PssQuestionConfig[]
}

export function getPssConfig() {
  return request<PssConfig>("/api/v1/pss-config")
}

export type TipIndicator = { key: string; label: string }

export type TipRow = {
  id: string | null
  tipOrder: number
  tipTitle: string
  tipText: string
  tipActions: string
  referenceName: string
  referenceUrl: string
  pssItems: string | null
  indicator: string | null
}

export type TipMetadata = {
  scenarios: string[]
  indicatorsByScenario: Record<string, TipIndicator[]>
}

export function getTipMetadata() {
  return request<TipMetadata>("/api/v1/tips/metadata")
}

export function getTips(scenarioId: string) {
  return request<{ rows: TipRow[] }>(`/api/v1/tips/${scenarioId}`)
}

export function saveTips(scenarioId: string, rows: TipRow[]) {
  return request<{ rows: TipRow[] }>(`/api/v1/tips/${scenarioId}`, {
    method: "PUT",
    body: JSON.stringify({ rows }),
  })
}

export function getAuditLog(page: number) {
  const params = new URLSearchParams({
    page: String(page),
    per_page: "20",
  })
  return request<AuditPage>(`/api/v1/audit-log?${params}`)
}
