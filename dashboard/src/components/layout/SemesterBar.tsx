import { useSemesterFilter } from "@/components/layout/SemesterFilter"
import {
  EDUCATION_OPTIONS,
  programmesForCategory,
} from "@/lib/profileOptions"

export function SemesterBar() {
  const {
    visibleSemesters,
    semesterId,
    educationCategory,
    faculty,
    chooseSemester,
    chooseEducationCategory,
    chooseFaculty,
  } = useSemesterFilter()
  const programmes = programmesForCategory(educationCategory === "all" ? "" : educationCategory)
  const showCategoryInLabel = educationCategory === "all"

  return (
    <div className="flex flex-wrap items-center gap-3 border-b px-4 py-3">
      <label className="flex items-center gap-2 text-sm">
        <span className="text-muted-foreground">Education</span>
        <select
          className="h-8 rounded-lg border border-input bg-background px-2 text-sm"
          value={educationCategory}
          onChange={(event) => chooseEducationCategory(event.target.value)}
        >
          <option value="all">All categories</option>
          {EDUCATION_OPTIONS.map((option) => (
            <option key={option} value={option}>
              {option}
            </option>
          ))}
        </select>
      </label>

      <label className="flex items-center gap-2 text-sm">
        <span className="text-muted-foreground">Semester</span>
        <select
          className="h-8 max-w-72 rounded-lg border border-input bg-background px-2 text-sm"
          value={semesterId}
          onChange={(event) => chooseSemester(event.target.value)}
        >
          <option value="all">All semesters</option>
          {visibleSemesters.map((semester) => (
            <option key={semester.id} value={semester.id}>
              {semester.name}
              {showCategoryInLabel ? ` (${semester.educationCategory})` : ""}
              {semester.isCurrent ? " (current)" : ""}
            </option>
          ))}
        </select>
      </label>

      {programmes.length > 0 && (
        <label className="flex min-w-0 items-center gap-2 text-sm">
          <span className="shrink-0 text-muted-foreground">
            {educationCategory === "PASUM" ? "Programme" : educationCategory === "all" ? "Faculty / programme" : "Faculty"}
          </span>
          <select
            className="h-8 min-w-0 max-w-md rounded-lg border border-input bg-background px-2 text-sm"
            value={faculty}
            onChange={(event) => chooseFaculty(event.target.value)}
          >
            <option value="all">
              {educationCategory === "PASUM" ? "All programmes" : educationCategory === "all" ? "All" : "All faculties"}
            </option>
            {programmes.map((option) => (
              <option key={option} value={option}>
                {option}
              </option>
            ))}
          </select>
        </label>
      )}
    </div>
  )
}
