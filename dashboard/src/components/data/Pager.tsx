import { Button } from "@/components/ui/button"

type PagerProps = {
  page: number
  pages: number
  total: number
  pageSize?: number
  onPage: (page: number) => void
}

function pageItems(page: number, pages: number): (number | "gap")[] {
  if (pages <= 7) {
    return Array.from({ length: pages }, (_, index) => index + 1)
  }
  const items = new Set<number>([1, pages, page - 1, page, page + 1])
  const numbers = [...items].filter((value) => value >= 1 && value <= pages).sort((a, b) => a - b)
  const result: (number | "gap")[] = []
  for (const value of numbers) {
    const previous = result[result.length - 1]
    if (typeof previous === "number" && value - previous > 1) result.push("gap")
    result.push(value)
  }
  return result
}

export function Pager({ page, pages, total, pageSize, onPage }: PagerProps) {
  if (total === 0) return null

  const from = pageSize ? Math.min(total, (page - 1) * pageSize + 1) : null
  const to = pageSize ? Math.min(total, page * pageSize) : null

  return (
    <div className="flex flex-wrap items-center justify-between gap-3 pt-3 text-sm">
      <p className="text-muted-foreground">
        {from && to ? `${from}–${to} of ${total}` : `${total} total · page ${page} of ${Math.max(pages, 1)}`}
      </p>
      {pages > 1 ? (
        <div className="flex flex-wrap items-center gap-1">
          <Button
            type="button"
            variant="outline"
            size="sm"
            disabled={page <= 1}
            onClick={() => onPage(page - 1)}
          >
            Previous
          </Button>
          {pageItems(page, pages).map((item, index) =>
            item === "gap" ? (
              <span key={`gap-${index}`} className="px-1 text-muted-foreground">
                …
              </span>
            ) : (
              <Button
                key={item}
                type="button"
                variant={item === page ? "default" : "outline"}
                size="sm"
                onClick={() => onPage(item)}
              >
                {item}
              </Button>
            ),
          )}
          <Button
            type="button"
            variant="outline"
            size="sm"
            disabled={page >= pages}
            onClick={() => onPage(page + 1)}
          >
            Next
          </Button>
        </div>
      ) : null}
    </div>
  )
}
