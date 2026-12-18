import { BrowserRouter, Navigate, Outlet, Route, Routes } from "react-router-dom"
import { DashboardLayout } from "@/components/layout/DashboardLayout"
import { SemesterFilterProvider } from "@/components/layout/SemesterFilter"
import { AssignmentPage } from "@/pages/AssignmentPage"
import { DemographicPage } from "@/pages/DemographicPage"
import { AuditLogPage } from "@/pages/AuditLogPage"
import { FlaggedPage } from "@/pages/FlaggedPage"
import { OverviewPage } from "@/pages/OverviewPage"
import { ReportPage } from "@/pages/ReportPage"
import { SessionsPage } from "@/pages/SessionsPage"
import { SleepPage } from "@/pages/SleepPage"
import { SocialPage } from "@/pages/SocialPage"
import { PssConfigPage } from "@/pages/PssConfigPage"
import { TipsPage } from "@/pages/TipsPage"
import { StudyPeriodPage } from "@/pages/StudyPeriodPage"

function AppLayout() {
  return (
    <DashboardLayout>
      <Outlet />
    </DashboardLayout>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <SemesterFilterProvider>
      <Routes>
        <Route element={<AppLayout />}>
          <Route index element={<Navigate to="/overview" replace />} />
          <Route path="overview" element={<OverviewPage />} />
          <Route path="sessions" element={<SessionsPage />} />
          <Route path="demographic" element={<DemographicPage />} />
          <Route path="assignment" element={<AssignmentPage />} />
          <Route path="sleep" element={<SleepPage />} />
          <Route path="social" element={<SocialPage />} />
          <Route path="flagged" element={<FlaggedPage />} />
          <Route path="report" element={<ReportPage />} />
          <Route path="audit-log" element={<AuditLogPage />} />
          <Route path="study-period" element={<StudyPeriodPage />} />
          <Route path="pss-questions" element={<PssConfigPage />} />
          <Route path="tips" element={<TipsPage />} />
          <Route path="*" element={<Navigate to="/overview" replace />} />
        </Route>
      </Routes>
      </SemesterFilterProvider>
    </BrowserRouter>
  )
}
