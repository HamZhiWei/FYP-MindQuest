import { useEffect, useMemo, useState } from "react"
import { downloadSemesterReportPdf } from "@/api/client"
import { ContentCard } from "@/components/content/ContentCard"
import { useSemesterFilter } from "@/components/layout/SemesterFilter"
import { Button } from "@/components/ui/button"
import { EDUCATION_OPTIONS } from "@/lib/profileOptions"
import type { EducationCategory } from "@/types/dashboard"

export function ReportPage() {
  const { semesters } = useSemesterFilter()
  const [category, setCategory] = useState<EducationCategory>("Undergraduate")
  const [semesterId, setSemesterId] = useState("")
  const [downloading, setDownloading] = useState(false)
  const [downloadError, setDownloadError] = useState("")

  const categorySemesters = useMemo(
    () => semesters.filter((row) => row.educationCategory === category),
    [semesters, category],
  )

  useEffect(() => {
    const current = categorySemesters.find((row) => row.isCurrent)
    setSemesterId(current?.id ?? categorySemesters[0]?.id ?? "")
  }, [category, categorySemesters])

  async function downloadPdf() {
    if (!semesterId) return
    setDownloading(true)
    setDownloadError("")
    try {
      await downloadSemesterReportPdf(category, semesterId)
    } catch (err) {
      setDownloadError(err instanceof Error ? err.message : "Could not download PDF")
    } finally {
      setDownloading(false)
    }
  }

  return (
    <ContentCard
      title="Semester report"
      description="Download a PDF briefing for counselors. Choose a higher education category."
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
      {categorySemesters.length > 0 ? (
        <label className="mt-4 grid max-w-sm gap-1 text-sm">
          <span className="text-muted-foreground">{category} semester</span>
          <select
            className="h-8 rounded-lg border border-input bg-background px-2 text-sm"
            value={semesterId}
            onChange={(event) => setSemesterId(event.target.value)}
          >
            {categorySemesters.map((semester) => (
              <option key={semester.id} value={semester.id}>
                {semester.name}
                {semester.isCurrent ? " (current)" : ""}
              </option>
            ))}
          </select>
        </label>
      ) : (
        <p className="mt-4 text-sm text-muted-foreground">
          No {category} semester yet. Add one under Study period.
        </p>
      )}
      <div className="mt-4 flex flex-wrap items-center gap-2">
        <Button type="button" onClick={() => void downloadPdf()} disabled={!semesterId || downloading}>
          {downloading ? "Preparing PDF…" : `Download ${category} PDF`}
        </Button>
        {downloadError ? <p className="text-sm text-destructive">{downloadError}</p> : null}
      </div>
    </ContentCard>
  )
}
