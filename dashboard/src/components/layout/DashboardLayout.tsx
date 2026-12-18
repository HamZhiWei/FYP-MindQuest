import { useEffect, useState, type ReactNode } from "react"
import { useNavigate } from "react-router-dom"
import { SidebarInset, SidebarProvider } from "@/components/ui/sidebar"
import { TooltipProvider } from "@/components/ui/tooltip"
import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import { AppSidebar } from "@/components/layout/AppSidebar"
import { Navbar } from "@/components/layout/Navbar"
import { SemesterBar } from "@/components/layout/SemesterBar"
import { useSemesterFilter } from "@/components/layout/SemesterFilter"
import { STUDY_PERIOD_PROMPT } from "@/keycloak"
import type { Semester } from "@/types/dashboard"

function todayInKualaLumpur() {
  return new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Kuala_Lumpur" }).format(new Date())
}

function studyPeriodNotice(semesters: Semester[], today: string) {
  const dated = semesters.filter((row) => row.semesterStart && row.semesterEnd)
  if (dated.length === 0) return "empty" as const
  const inside = dated.some(
    (row) => row.semesterStart! <= today && today <= row.semesterEnd!,
  )
  return inside ? null : ("outside" as const)
}

let loginNotice: "empty" | "outside" | "none" | null = null

function StudyPeriodPrompt() {
  const { semesters, semestersLoaded } = useSemesterFilter()
  const navigate = useNavigate()
  const [notice, setNotice] = useState<"empty" | "outside" | null>(null)

  useEffect(() => {
    if (!semestersLoaded) return
    if (sessionStorage.getItem(STUDY_PERIOD_PROMPT)) {
      if (loginNotice && loginNotice !== "none") setNotice(loginNotice)
      return
    }
    const next = studyPeriodNotice(semesters, todayInKualaLumpur())
    loginNotice = next ?? "none"
    sessionStorage.setItem(STUDY_PERIOD_PROMPT, "1")
    setNotice(next)
  }, [semestersLoaded, semesters])

  return (
    <Dialog open={notice !== null} onOpenChange={(open) => { if (!open) setNotice(null) }}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Set up the study period</DialogTitle>
          <DialogDescription>
            {notice === "outside"
              ? "Today is outside every study period. Update the semester dates so this term is covered."
              : "No study period is set up yet. Add a semester calendar before reading this term."}
          </DialogDescription>
        </DialogHeader>
        <DialogFooter>
          <Button type="button" variant="outline" onClick={() => setNotice(null)}>
            Not now
          </Button>
          <Button
            type="button"
            onClick={() => {
              setNotice(null)
              navigate("/study-period")
            }}
          >
            Go to Study period
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

type DashboardLayoutProps = {
  children: ReactNode
}

export function DashboardLayout({ children }: DashboardLayoutProps) {
  return (
    <TooltipProvider>
      <SidebarProvider>
        <AppSidebar />
        <SidebarInset>
          <Navbar />
          <SemesterBar />
          <StudyPeriodPrompt />
          <div className="flex flex-1 flex-col gap-4 p-4 md:p-6">{children}</div>
        </SidebarInset>
      </SidebarProvider>
    </TooltipProvider>
  )
}
