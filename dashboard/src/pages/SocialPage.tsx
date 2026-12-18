import { getScenario } from "@/api/client"
import { CountColumns } from "@/components/charts/Charts"
import { useSemesterFilter } from "@/components/layout/SemesterFilter"
import { ContentCard } from "@/components/content/ContentCard"
import { QueryStatus } from "@/components/data/QueryStatus"
import { useApiQuery } from "@/hooks/useApiQuery"

const LETTERS = ["A", "B", "C", "D"] as const

const OPTION_LINES: Record<string, string[]> = {
  social_frequency: [
    "Almost every day\nVery often",
    "Several times\na week\nOften",
    "About once\na week\nSometimes",
    "Rarely or never",
  ],
  perceived_support: [
    "Very confident\nA great deal\nVery likely",
    "Somewhat\nconfident\nQuite a lot\nSomewhat likely",
    "Slightly\nconfident\nA little\nSlightly likely",
    "Not confident\nat all\nNot at all\nVery unlikely",
  ],
  belonging: [
    "Almost always\nVery strongly",
    "Often\nSomewhat\nstrongly",
    "Sometimes\nSlightly",
    "Rarely or never\nNot at all",
  ],
  loneliness: ["Never", "Rarely", "Sometimes", "Often"],
}

const OPTION_NOTE: Record<string, string> = {
  social_frequency: "Top line is lunch and after class. Bottom line is campus activities.",
  perceived_support:
    "Each line is one scene, in order: exams, a personal problem, then help with an assignment.",
  belonging: "Top line is group work and being yourself. Bottom line is the club scene.",
  loneliness: "How often that feeling comes up, across the three scenes.",
}

export function SocialPage() {
  const { semesterId, educationCategory, faculty } = useSemesterFilter()
  const query = useApiQuery(
    () => getScenario("social-interaction", { semesterId, educationCategory, faculty }),
    [semesterId, educationCategory, faculty],
  )
  const data = query.data

  return (
    <QueryStatus loading={query.loading} error={query.error} empty={data?.sessions === 0}>
      {data ? (
        <div className="grid gap-4 md:grid-cols-2">
          {data.likert.map((row) => (
            <ContentCard key={row.key} title={row.label} description={OPTION_NOTE[row.key]}>
              <CountColumns
                rows={LETTERS.map((letter, index) => ({
                  label: OPTION_LINES[row.key]?.[index] ?? letter,
                  value: row.counts[letter],
                }))}
              />
            </ContentCard>
          ))}
        </div>
      ) : null}
    </QueryStatus>
  )
}
