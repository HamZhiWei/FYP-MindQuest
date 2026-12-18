import { BrowserRouter, Navigate, Outlet, Route, Routes } from "react-router-dom"
import { DashboardLayout } from "@/components/layout/DashboardLayout"
import { SemesterFilterProvider } from "@/components/layout/SemesterFilter"
import { OverviewPage } from "@/pages/OverviewPage"
import { SessionsPage } from "@/pages/SessionsPage"
import { AuditLogPage } from "@/pages/AuditLogPage"
import { AssignmentPage } from "@/pages/AssignmentPage"
import { SleepPage } from "@/pages/SleepPage"
import { SocialPage } from "@/pages/SocialPage"
import { StudyPeriodPage } from "@/pages/StudyPeriodPage"
import { DemographicPage } from "@/pages/DemographicPage"
import { FlaggedPage } from "@/pages/FlaggedPage"
import { TipsPage } from "@/pages/TipsPage"
import { PssConfigPage } from "@/pages/PssConfigPage"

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
          <Route path="audit-log" element={<AuditLogPage />} />
          <Route path="assignment" element={<AssignmentPage />} />
          <Route path="sleep" element={<SleepPage />} />
          <Route path="social" element={<SocialPage />} />
          <Route path="study-period" element={<StudyPeriodPage />} />
          <Route path="demographic" element={<DemographicPage />} />
          <Route path="flagged" element={<FlaggedPage />} />
          <Route path="tips" element={<TipsPage />} />
          <Route path="pss-questions" element={<PssConfigPage />} />
          <Route path="*" element={<Navigate to="/overview" replace />} />
        </Route>
      </Routes>
      </SemesterFilterProvider>
    </BrowserRouter>
  )
}
