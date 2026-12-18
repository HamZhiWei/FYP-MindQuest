import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react"
import { getSemesters } from "@/api/client"
import { programmesForCategory } from "@/lib/profileOptions"
import type { Semester } from "@/types/dashboard"

type SemesterFilterValue = {
  semesters: Semester[]
  visibleSemesters: Semester[]
  semesterId: string
  educationCategory: string
  faculty: string
  semestersLoaded: boolean
  chooseSemester: (id: string) => void
  chooseEducationCategory: (category: string) => void
  chooseFaculty: (faculty: string) => void
  reload: () => Promise<void>
}

const SemesterFilterContext = createContext<SemesterFilterValue | null>(null)

function asSemesterRows(rows: Semester[] | unknown): Semester[] {
  return Array.isArray(rows) ? rows : []
}

function defaultSemesterId(rows: Semester[] | unknown, category: string): string {
  if (category === "all") return "all"
  const pool = asSemesterRows(rows).filter((row) => row.educationCategory === category)
  return pool.find((row) => row.isCurrent)?.id ?? "all"
}

export function SemesterFilterProvider({ children }: { children: ReactNode }) {
  const [semesters, setSemesters] = useState<Semester[]>([])
  const [semesterId, setSemesterId] = useState<string | null>(null)
  const [educationCategory, setEducationCategory] = useState("all")
  const [faculty, setFaculty] = useState("all")
  const [ready, setReady] = useState(false)
  const [semestersLoaded, setSemestersLoaded] = useState(false)

  const visibleSemesters = useMemo(() => {
    const list = asSemesterRows(semesters)
    if (educationCategory === "all") return list
    return list.filter((row) => row.educationCategory === educationCategory)
  }, [semesters, educationCategory])

  async function reload() {
    const rows = asSemesterRows(await getSemesters())
    setSemesters(rows)
    setSemestersLoaded(true)
    setSemesterId((current) => {
      if (current === "all") return current
      if (current && rows.some((row) => row.id === current)) return current
      return defaultSemesterId(rows, educationCategory)
    })
    setReady(true)
  }

  useEffect(() => {
    void reload().catch(() => setReady(true))
  }, [])

  function chooseSemester(id: string) {
    setSemesterId(id)
  }

  function chooseEducationCategory(category: string) {
    setEducationCategory(category)
    setFaculty((current) => {
      if (current === "all") return current
      const allowed = programmesForCategory(category === "all" ? "" : category)
      return allowed.includes(current) ? current : "all"
    })
    setSemesterId((current) => {
      if (current === "all" || !current) return "all"
      const selected = asSemesterRows(semesters).find((row) => row.id === current)
      if (!selected) return "all"
      if (category !== "all" && selected.educationCategory !== category) {
        return defaultSemesterId(semesters, category)
      }
      return current
    })
  }

  function chooseFaculty(value: string) {
    setFaculty(value)
  }

  if (!ready) {
    return <p className="p-6 text-sm text-muted-foreground">Loading filters…</p>
  }

  return (
    <SemesterFilterContext.Provider
      value={{
        semesters,
        visibleSemesters,
        semesterId: semesterId ?? "all",
        educationCategory,
        faculty,
        semestersLoaded,
        chooseSemester,
        chooseEducationCategory,
        chooseFaculty,
        reload,
      }}
    >
      {children}
    </SemesterFilterContext.Provider>
  )
}

export function useSemesterFilter() {
  const value = useContext(SemesterFilterContext)
  if (!value) {
    throw new Error("useSemesterFilter must be used inside SemesterFilterProvider")
  }
  return value
}
