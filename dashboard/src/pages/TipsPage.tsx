import { ArrowDownFromLine, ArrowUpToLine, Pencil, Plus, Trash2 } from "lucide-react"
import { useEffect, useRef, useState } from "react"
import {
  getTipMetadata,
  getTips,
  saveTips,
  type TipIndicator,
  type TipMetadata,
  type TipRow,
} from "@/api/client"
import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"

const SCENARIOS = [
  { id: "assignment-deadline", label: "Assignment" },
  { id: "sleep-decisions", label: "Sleep" },
  { id: "social-interaction", label: "Social" },
] as const

function blankTip(indicator: string): TipRow {
  return {
    id: null,
    tipOrder: 0,
    tipTitle: "",
    tipText: "",
    tipActions: "",
    referenceName: "",
    referenceUrl: "",
    pssItems: null,
    indicator,
  }
}

function loadedTip(row: TipRow): TipRow {
  return {
    ...blankTip(row.indicator ?? ""),
    ...row,
    tipTitle: row.tipTitle ?? "",
    tipActions: row.tipActions ?? "",
    referenceName: row.referenceName ?? "",
    referenceUrl: row.referenceUrl ?? "",
  }
}

function trimmedTip(row: TipRow): TipRow {
  return {
    ...row,
    tipTitle: row.tipTitle.trim(),
    tipText: row.tipText.trim(),
    tipActions: row.tipActions.trim(),
    referenceName: row.referenceName.trim(),
    referenceUrl: row.referenceUrl.trim(),
  }
}

function orderedTips(list: TipRow[], indicators: TipIndicator[]): TipRow[] {
  const known = new Set(indicators.map((indicator) => indicator.key))
  const extraKeys = [...new Set(list.map((row) => row.indicator ?? "").filter((key) => key && !known.has(key)))]
  const keys = [
    ...indicators.map((indicator) => indicator.key),
    ...extraKeys,
    ...(list.some((row) => !row.indicator) ? [""] : []),
  ]
  return keys
    .flatMap((key) => list.filter((row) => (row.indicator ?? "") === key))
    .filter((row) => row.tipText.trim())
    .map((row, index) => ({ ...trimmedTip(row), tipOrder: index + 1 }))
}

export function TipsPage() {
  const [scenarioId, setScenarioId] = useState<string>(SCENARIOS[0].id)
  const scenarioRef = useRef(scenarioId)
  scenarioRef.current = scenarioId
  const draftToken = useRef(0)
  const [meta, setMeta] = useState<TipMetadata | null>(null)
  const [rows, setRows] = useState<TipRow[]>([])
  const [loading, setLoading] = useState(true)
  const [ready, setReady] = useState(false)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState("")
  const [draft, setDraft] = useState<{ tip: TipRow; index: number | null } | null>(null)
  const [draftError, setDraftError] = useState("")

  useEffect(() => {
    void getTipMetadata()
      .then(setMeta)
      .catch((err: unknown) => {
        setError(err instanceof Error ? err.message : "Could not load tip setup")
      })
  }, [])

  useEffect(() => {
    let current = true
    setLoading(true)
    setReady(false)
    setError("")
    void getTips(scenarioId)
      .then((payload) => {
        if (!current) return
        setRows(payload.rows.map(loadedTip))
        setReady(true)
      })
      .catch((err: unknown) => {
        if (!current) return
        setRows([])
        setError(err instanceof Error ? err.message : "Could not load tips")
      })
      .finally(() => {
        if (current) setLoading(false)
      })
    return () => {
      current = false
    }
  }, [scenarioId])

  const indicators = meta?.indicatorsByScenario[scenarioId] ?? []
  const known = new Set(indicators.map((indicator) => indicator.key))
  const extraKeys = [...new Set(rows.map((row) => row.indicator ?? "").filter((key) => key && !known.has(key)))]
  const groups: TipIndicator[] = [
    ...indicators,
    ...extraKeys.map((key) => ({ key, label: key })),
    ...(rows.some((row) => !row.indicator) ? [{ key: "", label: "No score" }] : []),
  ]

  function closeDraft() {
    draftToken.current += 1
    setDraft(null)
  }

  function chooseScenario(next: string) {
    if (next === scenarioId) return
    if (draft && !window.confirm("This suggestion is not saved. Switch and discard it?")) return
    setSaving(false)
    closeDraft()
    setScenarioId(next)
  }

  function openDraft(tip: TipRow, index: number | null) {
    draftToken.current += 1
    setDraftError("")
    setDraft({ tip, index })
  }

  function patchDraft(patch: Partial<TipRow>) {
    setDraft((current) => current && { ...current, tip: { ...current.tip, ...patch } })
  }

  async function persist(next: TipRow[], closeModal: boolean) {
    if (!ready || saving) return
    const savingScenario = scenarioId
    const token = draftToken.current
    setSaving(true)
    setError("")
    setDraftError("")
    try {
      const result = await saveTips(savingScenario, orderedTips(next, indicators))
      if (scenarioRef.current !== savingScenario) return
      setRows(result.rows.map(loadedTip))
      if (closeModal && draftToken.current === token) setDraft(null)
    } catch (err: unknown) {
      if (scenarioRef.current !== savingScenario) return
      const message = err instanceof Error ? err.message : "Could not save tips"
      if (closeModal) setDraftError(message)
      else setError(message)
    } finally {
      if (scenarioRef.current === savingScenario) setSaving(false)
    }
  }

  function moveTip(index: number, direction: -1 | 1) {
    const key = rows[index]?.indicator ?? ""
    const members = rows
      .map((row, rowIndex) => ({ row, rowIndex }))
      .filter(({ row }) => (row.indicator ?? "") === key)
    const place = members.findIndex((member) => member.rowIndex === index)
    const neighbor = members[place + direction]
    if (!neighbor) return
    const next = rows.slice()
    const other = neighbor.rowIndex
    ;[next[index], next[other]] = [next[other], next[index]]
    void persist(next, false)
  }

  function saveDraft() {
    if (!draft || !draft.tip.tipText.trim()) {
      setDraftError("Write the suggestion before saving.")
      return
    }
    const tip = trimmedTip(draft.tip)
    const next = draft.index === null
      ? [...rows, tip]
      : rows.map((row, index) => (index === draft.index ? tip : row))
    void persist(next, true)
  }

  return (
    <div className="grid gap-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-2">
          {SCENARIOS.map((scenario) => (
            <Button
              key={scenario.id}
              type="button"
              size="sm"
              variant={scenarioId === scenario.id ? "default" : "outline"}
              onClick={() => chooseScenario(scenario.id)}
            >
              {scenario.label}
            </Button>
          ))}
        </div>
      </div>

      <p className="text-sm text-muted-foreground">
        A suggestion has the student action and its source. Related scores, such as hours slept and putting off sleep, share one suggestion. Students see the ones that match their highest scores.
      </p>

      {error ? <p className="text-sm text-destructive">{error}</p> : null}

      {loading ? (
        <p className="text-sm text-muted-foreground">Loading tips…</p>
      ) : (
        groups.map((group) => {
          const members = rows
            .map((row, index) => ({ row, index }))
            .filter(({ row }) => (row.indicator ?? "") === group.key)
          return (
            <section key={group.key} className="grid gap-3">
              <div className="flex items-center justify-between gap-3">
                <h2 className="text-sm font-medium">{group.label}</h2>
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  onClick={() => openDraft(blankTip(group.key), null)}
                >
                  <Plus />
                  Add
                </Button>
              </div>
              {members.map(({ row, index }, place) => (
                <div key={row.id ?? `new-${index}`} className="grid gap-2 rounded-md border p-3">
                  <p className="text-sm font-medium">{row.tipTitle || "Untitled"}</p>
                  <p className="text-sm whitespace-pre-wrap">{row.tipText}</p>
                  {row.tipActions ? (
                    <p className="text-sm whitespace-pre-wrap text-muted-foreground">{row.tipActions}</p>
                  ) : null}
                  {row.referenceName || row.referenceUrl ? (
                    <p className="text-sm text-muted-foreground">
                      {[row.referenceName, row.referenceUrl].filter(Boolean).join(" ")}
                    </p>
                  ) : null}
                  <div className="flex justify-end gap-2">
                    <Button
                      type="button"
                      size="xs"
                      variant="outline"
                      disabled={saving || place === 0}
                      onClick={() => moveTip(index, -1)}
                    >
                      <ArrowUpToLine />
                      Move up
                    </Button>
                    <Button
                      type="button"
                      size="xs"
                      variant="outline"
                      disabled={saving || place === members.length - 1}
                      onClick={() => moveTip(index, 1)}
                    >
                      <ArrowDownFromLine />
                      Move down
                    </Button>
                    <Button type="button" size="xs" variant="outline" onClick={() => openDraft(row, index)}>
                      <Pencil />
                      Edit
                    </Button>
                    <Button
                      type="button"
                      size="xs"
                      variant="outline"
                      disabled={saving}
                      onClick={() => void persist(rows.filter((_, i) => i !== index), false)}
                    >
                      <Trash2 />
                      Remove
                    </Button>
                  </div>
                </div>
              ))}
            </section>
          )
        })
      )}

      <Dialog open={draft !== null} onOpenChange={(open) => { if (!open) closeDraft() }}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>
              {draft?.index === null ? "Add" : "Edit"}{" "}
              {groups.find((group) => group.key === (draft?.tip.indicator ?? ""))?.label ?? "suggestion"}
            </DialogTitle>
            <DialogDescription>Students see this when the score matches.</DialogDescription>
          </DialogHeader>
          <input
            value={draft?.tip.tipTitle ?? ""}
            onChange={(event) => patchDraft({ tipTitle: event.target.value })}
            placeholder="Title"
            className="w-full rounded-md border bg-background px-3 py-2 text-sm"
            aria-label="Title"
          />
          <textarea
            value={draft?.tip.tipText ?? ""}
            onChange={(event) => patchDraft({ tipText: event.target.value })}
            rows={4}
            placeholder="Suggestion for the student"
            className="w-full rounded-md border bg-background px-3 py-2 text-sm"
            aria-label="Suggestion"
          />
          <textarea
            value={draft?.tip.tipActions ?? ""}
            onChange={(event) => patchDraft({ tipActions: event.target.value })}
            rows={3}
            placeholder="One recommended action per line"
            className="w-full rounded-md border bg-background px-3 py-2 text-sm"
            aria-label="Actions"
          />
          <input
            value={draft?.tip.referenceName ?? ""}
            onChange={(event) => patchDraft({ referenceName: event.target.value })}
            placeholder="Source name"
            className="w-full rounded-md border bg-background px-3 py-2 text-sm"
            aria-label="Source name"
          />
          <input
            value={draft?.tip.referenceUrl ?? ""}
            onChange={(event) => patchDraft({ referenceUrl: event.target.value })}
            placeholder="Source URL"
            className="w-full rounded-md border bg-background px-3 py-2 text-sm"
            aria-label="Source URL"
          />
          {draftError ? <p className="text-sm text-destructive">{draftError}</p> : null}
          <DialogFooter>
            <Button type="button" variant="outline" onClick={closeDraft} disabled={saving}>
              Cancel
            </Button>
            <Button type="button" onClick={saveDraft} disabled={saving}>
              {saving ? "Saving…" : "Save"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}
