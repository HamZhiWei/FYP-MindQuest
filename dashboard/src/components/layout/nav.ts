import {
  BookOpen,
  ClipboardList,
  CalendarDays,
  FileText,
  Flag,
  Lightbulb,
  ListChecks,
  LayoutDashboard,
  Moon,
  PieChart,
  ScrollText,
  Users,
  type LucideIcon,
} from "lucide-react"

export type NavItem = {
  title: string
  path: string
  description: string
  icon: LucideIcon
}

export type NavSection = {
  label: string
  items: NavItem[]
}

export const navSections: NavSection[] = [
  {
    label: "Analytics",
    items: [
      {
        title: "Overview",
        path: "/overview",
        description: "Risk bands, completion, and scenario composites",
        icon: LayoutDashboard,
      },
      {
        title: "Sessions",
        path: "/sessions",
        description: "Paginated play sessions",
        icon: ClipboardList,
      },
      {
        title: "Demographic",
        path: "/demographic",
        description: "Profiles, and PSS-10 against the journey score",
        icon: PieChart,
      },
      {
        title: "Assignment",
        path: "/assignment",
        description: "Assignment Deadline choices and indicators",
        icon: BookOpen,
      },
      {
        title: "Sleep",
        path: "/sleep",
        description: "Bedtime, wake time, and sleep indicators",
        icon: Moon,
      },
      {
        title: "Social",
        path: "/social",
        description: "Likert indicators from the social scenes",
        icon: Users,
      },
    ],
  },
  {
    label: "Setup",
    items: [
      {
        title: "Study period",
        path: "/study-period",
        description: "Per education category: semester, mid-sem, study, and finals date ranges",
        icon: CalendarDays,
      },
      {
        title: "PSS questions",
        path: "/pss-questions",
        description: "The ten PSS-10 questions students answer",
        icon: ListChecks,
      },
      {
        title: "Tips",
        path: "/tips",
        description: "Suggestions students see after a finished journey",
        icon: Lightbulb,
      },
    ],
  },
  {
    label: "Review",
    items: [
      {
        title: "Flagged",
        path: "/flagged",
        description: "Sessions flagged for very fast responses",
        icon: Flag,
      },
      {
        title: "Report",
        path: "/report",
        description: "Download a PDF briefing per education category",
        icon: FileText,
      },
      {
        title: "Audit log",
        path: "/audit-log",
        description: "Paginated staff actions",
        icon: ScrollText,
      },
    ],
  },
]

export const navItems = navSections.flatMap((section) => section.items)

export function findNavItem(pathname: string) {
  return navItems.find(
    (item) => pathname === item.path || pathname.startsWith(`${item.path}/`),
  )
}
