import { useEffect, useState } from "react"
import { Search } from "lucide-react"
import {
  backfillSemester,
  createSemester,
  searchSemesters,
  setCurrentSemester,
  updateSemester,
} from "@/api/client"
import { useSemesterFilter } from "@/components/layout/SemesterFilter"
import { Button } from "@/components/ui/button"
import { ContentCard } from "@/components/content/ContentCard"
import { Pager } from "@/components/data/Pager"
import { QueryStatus } from "@/components/data/QueryStatus"
import { useApiQuery } from "@/hooks/useApiQuery"
import { useDebouncedValue } from "@/hooks/useDebouncedValue"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { EDUCATION_OPTIONS } from "@/lib/profileOptions"
import type { EducationCategory, Semester } from "@/types/dashboard"

type FormState = {
  name: string
  semesterStart: string
  semesterEnd: string
  midsemStart: string
  midsemEnd: string
  studyStart: string
  studyEnd: string
  finalsStart: string
  finalsEnd: string
}

const PAGE_SIZE = 5

const emptyForm: FormState = {
  name: "",
  semesterStart: "",
  semesterEnd: "",
  midsemStart: "",
  midsemEnd: "",
  studyStart: "",
  studyEnd: "",
  finalsStart: "",
  finalsEnd: "",
}

function formFromSemester(semester: Semester): FormState {
  return {
    name: semester.name,
    semesterStart: semester.semesterStart ?? "",
    semesterEnd: semester.semesterEnd ?? "",
    midsemStart: semester.midsemStart ?? "",
    midsemEnd: semester.midsemEnd ?? "",
    studyStart: semester.studyStart ?? "",
    studyEnd: semester.studyEnd ?? "",
    finalsStart: semester.finalsStart ?? "",
    finalsEnd: semester.finalsEnd ?? "",
  }
}

function calendarPayload(form: FormState) {
  return {
    name: form.name.trim(),
    semesterStart: form.semesterStart || null,
    semesterEnd: form.semesterEnd || null,
    midsemStart: form.midsemStart || null,
    midsemEnd: form.midsemEnd || null,
    studyStart: form.studyStart || null,
    studyEnd: form.studyEnd || null,
    finalsStart: form.finalsStart || null,
    finalsEnd: form.finalsEnd || null,
  }
}

function rangeLabel(start: string | null, end: string | null) {
  if (!start && !end) return "No dates yet"
  if (start && end) return `${start} → ${end}`
  return start || end || "No dates yet"
}

export function StudyPeriodPage() {
  const { reload } = useSemesterFilter()
  const [category, setCategory] = useState<EducationCategory>("Undergraduate")
  const [message, setMessage] = useState("")
  const [saving, setSaving] = useState(false)
  const [modalOpen, setModalOpen] = useState(false)
  const [editing, setEditing] = useState<Semester | null>(null)
  const [form, setForm] = useState<FormState>(emptyForm)
  const [formError, setFormError] = useState("")
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState("")
  const debouncedSearch = useDebouncedValue(search.trim(), 300)

  useEffect(() => {
    setMessage("")
    setSearch("")
    setPage(1)
  }, [category])

  useEffect(() => {
    setPage(1)
  }, [debouncedSearch])

  const list = useApiQuery(
    () => searchSemesters({
      educationCategory: category,
      q: debouncedSearch,
      page,
      perPage: PAGE_SIZE,
    }),
    [category, debouncedSearch, page],
  )
  const pagedSemesters = Array.isArray(list.data?.semesters) ? list.data.semesters : []
  const total = typeof list.data?.total === "number" ? list.data.total : 0

  function patchForm<K extends keyof FormState>(key: K, value: FormState[K]) {
    setForm((current) => ({ ...current, [key]: value }))
  }

  function openAdd() {
    setEditing(null)
    setForm(emptyForm)
    setFormError("")
    setModalOpen(true)
  }

  function openEdit(semester: Semester) {
    setEditing(semester)
    setForm(formFromSemester(semester))
    setFormError("")
    setModalOpen(true)
  }

  async function saveModal() {
    const payload = calendarPayload(form)
    if (!payload.name) {
      setFormError("Semester name is required")
      return
    }
    setSaving(true)
    setFormError("")
    setMessage("")
    try {
      if (editing) {
        await updateSemester(editing.id, payload)
        setMessage("Saved")
      } else {
        await createSemester(payload.name, category, payload)
        setPage(1)
        setMessage(`Semester added for ${category}`)
      }
      await reload()
      list.reload()
      setModalOpen(false)
    } catch (err) {
      setFormError(err instanceof Error ? err.message : "Save failed")
    } finally {
      setSaving(false)
    }
  }

  async function makeCurrent(semester: Semester) {
    setSaving(true)
    try {
      await setCurrentSemester(semester.id)
      await reload()
      list.reload()
      setMessage(`This semester is now current for ${category}. New ${category} plays are tagged to it.`)
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Could not set current semester")
    } finally {
      setSaving(false)
    }
  }

  async function backfill(semester: Semester) {
    setSaving(true)
    try {
      const result = await backfillSemester(semester.id)
      list.reload()
      setMessage(
        `${result.updated} ${category} session${result.updated === 1 ? "" : "s"} tagged from the calendar dates.`,
      )
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Backfill failed")
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="grid gap-4">
      <ContentCard
        title="Education category"
        description="Each higher-education category has its own semester calendar."
      >
        <div className="flex flex-wrap gap-2">
          {EDUCATION_OPTIONS.map((option) => (
            <Button
              key={option}
              type="button"
              size="sm"
              variant={category === option ? "default" : "outline"}
              onClick={() => setCategory(option)}
            >
              {option}
            </Button>
          ))}
        </div>
      </ContentCard>

      <ContentCard
        title={`${category} semesters`}
        description={`New ${category} plays use the current semester for this category. Add a semester to set its calendar.`}
      >
        <div className="flex flex-wrap items-center gap-2">
          <div className="relative min-w-56 flex-1">
            <Search className="pointer-events-none absolute top-1/2 left-2.5 size-4 -translate-y-1/2 text-muted-foreground" />
            <Input
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Search semester name"
              className="pl-8"
              aria-label={`Search ${category} semesters`}
            />
          </div>
          <Button type="button" onClick={openAdd} disabled={saving}>
            Add semester
          </Button>
        </div>
        <div className="mt-4">
          <QueryStatus
            loading={list.loading}
            error={list.error}
            empty={total === 0}
            emptyText={
              debouncedSearch
                ? `No ${category} semesters match “${debouncedSearch}”.`
                : `No semesters for ${category} yet. Add one to configure its calendar.`
            }
          >
            <ul className="grid gap-2">
              {pagedSemesters.map((semester) => (
                <li
                  key={semester.id}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-border px-3 py-2"
                >
                  <div className="min-w-0">
                    <p className="text-sm font-medium">
                      {semester.name}
                      {semester.isCurrent ? (
                        <span className="ml-2 text-xs font-normal text-muted-foreground">
                          current
                        </span>
                      ) : null}
                    </p>
                    <p className="text-sm text-muted-foreground">
                      {rangeLabel(semester.semesterStart, semester.semesterEnd)}
                    </p>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <Button type="button" size="sm" variant="outline" onClick={() => openEdit(semester)}>
                      Edit
                    </Button>
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      onClick={() => void makeCurrent(semester)}
                      disabled={saving || semester.isCurrent}
                    >
                      {semester.isCurrent ? `Current for ${category}` : "Set as current"}
                    </Button>
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      onClick={() => void backfill(semester)}
                      disabled={saving}
                    >
                      Tag sessions
                    </Button>
                  </div>
                </li>
              ))}
            </ul>
            <Pager
              page={list.data?.page ?? 1}
              pages={list.data?.pages ?? 1}
              total={total}
              pageSize={PAGE_SIZE}
              onPage={setPage}
            />
          </QueryStatus>
        </div>
        {message ? <p className="mt-3 text-sm text-muted-foreground">{message}</p> : null}
      </ContentCard>

      <Dialog open={modalOpen} onOpenChange={setModalOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>{editing ? editing.name : "Add semester"}</DialogTitle>
            <DialogDescription>
              Set the overall semester dates first, then the mid-sem, study, and final-exam ranges inside it.
              Teaching weeks are calculated automatically.
            </DialogDescription>
          </DialogHeader>

          <div className="grid gap-1 text-sm">
            <span className="text-muted-foreground">Semester name</span>
            <Input
              value={form.name}
              onChange={(event) => patchForm("name", event.target.value)}
              placeholder={`2026/2027 ${category}`}
            />
          </div>

          <DateRange
            title="Semester calendar"
            hint="Overall teaching calendar for this category."
            start={form.semesterStart}
            end={form.semesterEnd}
            onStart={(value) => patchForm("semesterStart", value)}
            onEnd={(value) => patchForm("semesterEnd", value)}
          />
          <DateRange
            title="Mid-sem break"
            hint="Must sit inside the semester calendar."
            start={form.midsemStart}
            end={form.midsemEnd}
            onStart={(value) => patchForm("midsemStart", value)}
            onEnd={(value) => patchForm("midsemEnd", value)}
          />
          <DateRange
            title="Study week"
            hint="Must sit inside the semester calendar."
            start={form.studyStart}
            end={form.studyEnd}
            onStart={(value) => patchForm("studyStart", value)}
            onEnd={(value) => patchForm("studyEnd", value)}
          />
          <DateRange
            title="Final exam"
            hint="Must sit inside the semester calendar."
            start={form.finalsStart}
            end={form.finalsEnd}
            onStart={(value) => patchForm("finalsStart", value)}
            onEnd={(value) => patchForm("finalsEnd", value)}
          />

          {formError ? <p className="text-sm text-destructive">{formError}</p> : null}

          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => setModalOpen(false)} disabled={saving}>
              Cancel
            </Button>
            <Button type="button" onClick={() => void saveModal()} disabled={saving}>
              {saving ? "Saving…" : "Save"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}

function DateRange({
  title,
  hint,
  start,
  end,
  onStart,
  onEnd,
}: {
  title: string
  hint: string
  start: string
  end: string
  onStart: (value: string) => void
  onEnd: (value: string) => void
}) {
  return (
    <div className="grid gap-3 border-t pt-4">
      <div>
        <p className="text-sm font-medium">{title}</p>
        <p className="text-sm text-muted-foreground">{hint}</p>
      </div>
      <div className="flex flex-wrap items-end gap-3">
        <label className="grid gap-1 text-sm">
          <span className="text-muted-foreground">Start</span>
          <Input type="date" value={start} onChange={(event) => onStart(event.target.value)} />
        </label>
        <label className="grid gap-1 text-sm">
          <span className="text-muted-foreground">End</span>
          <Input type="date" value={end} onChange={(event) => onEnd(event.target.value)} />
        </label>
      </div>
    </div>
  )
}
