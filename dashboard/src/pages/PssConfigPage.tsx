import { useEffect, useState } from "react"
import { getPssConfig, type PssQuestionConfig } from "@/api/client"
import { ContentCard } from "@/components/content/ContentCard"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"

// Same points as PSS10Response.compute_total: forward items as answered, Q6–Q9 as 4 minus the answer.
const ANSWER_POINTS = [
  { answer: "Never", forward: 0, reversed: 4 },
  { answer: "Almost never", forward: 1, reversed: 3 },
  { answer: "Sometimes", forward: 2, reversed: 2 },
  { answer: "Fairly often", forward: 3, reversed: 1 },
  { answer: "Very often", forward: 4, reversed: 0 },
]

const STRESS_BANDS = [
  { total: "0–13", level: "Low" },
  { total: "14–26", level: "Moderate" },
  { total: "27–40", level: "High" },
]

export function PssConfigPage() {
  const [questions, setQuestions] = useState<PssQuestionConfig[] | null>(null)
  const [error, setError] = useState("")

  useEffect(() => {
    void getPssConfig()
      .then((payload) => setQuestions(payload.questions))
      .catch((err: unknown) => {
        setError(err instanceof Error ? err.message : "Could not load PSS questions")
      })
  }, [])

  if (error) {
    return <p className="text-sm text-destructive">{error}</p>
  }
  if (!questions) {
    return <p className="text-sm text-muted-foreground">Loading PSS questions…</p>
  }

  return (
    <div className="grid gap-4">
      <ContentCard
        title="PSS-10 questions"
        description="The ten questions students answer."
      >
        <div className="grid gap-4">
          {questions.map((question) => (
            <div key={question.id} className="flex flex-wrap items-start gap-2 border-b pb-4 last:border-0 last:pb-0">
              <Tooltip>
                <TooltipTrigger asChild>
                  <button type="button" className="shrink-0 text-sm font-medium underline decoration-dotted underline-offset-4">
                    Q{question.id}
                  </button>
                </TooltipTrigger>
                <TooltipContent>{question.label}</TooltipContent>
              </Tooltip>
              <p className="min-w-0 flex-1 text-sm">{question.prompt}</p>
              {question.reverseScored ? (
                <span className="text-xs text-muted-foreground">Reverse scored</span>
              ) : null}
            </div>
          ))}
        </div>
      </ContentCard>
      <ContentCard
        title="How the score is counted"
        description="Each answer is 0 to 4. Q6–Q9 are reversed, then all ten are added. The total runs from 0 to 40. Same cutoffs as the stored stress band."
      >
        <table className="w-full text-left text-sm">
          <thead className="text-muted-foreground">
            <tr className="border-b">
              <th className="py-2 font-medium">How often</th>
              <th className="py-2 text-right font-medium">Q1–Q5, Q10</th>
              <th className="py-2 text-right font-medium">Q6–Q9</th>
            </tr>
          </thead>
          <tbody>
            {ANSWER_POINTS.map((row) => (
              <tr key={row.answer} className="border-b last:border-0">
                <td className="py-2">{row.answer}</td>
                <td className="py-2 text-right tabular-nums">{row.forward}</td>
                <td className="py-2 text-right tabular-nums">{row.reversed}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="mt-3 text-sm text-muted-foreground">
          Very often on Q1 counts as 4. Very often on Q6 counts as 0, because that question asks about feeling able to cope.
        </p>
        <table className="mt-4 w-full text-left text-sm">
          <thead className="text-muted-foreground">
            <tr className="border-b">
              <th className="py-2 font-medium">Total</th>
              <th className="py-2 font-medium">Stress level</th>
            </tr>
          </thead>
          <tbody>
            {STRESS_BANDS.map((row) => (
              <tr key={row.level} className="border-b last:border-0">
                <td className="py-2 tabular-nums">{row.total}</td>
                <td className="py-2">{row.level}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </ContentCard>
    </div>
  )
}
