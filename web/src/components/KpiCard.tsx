import { ChevronRight } from 'lucide-react'

/** A headline number that opens its details. The whole tile is the button. */
export function KpiCard({ label, value, sublabel, onOpen }: { label: string; value: string; sublabel: string; onOpen: () => void }) {
  return (
    <button
      type="button"
      onClick={onOpen}
      className="group flex flex-col items-start rounded-xl border bg-card px-4 py-3.5 text-left transition-colors hover:border-primary/40 focus-visible:ring-3 focus-visible:ring-ring/50 focus-visible:outline-none"
    >
      <span className="text-sm text-muted-foreground">{label}</span>
      <span className="tabular mt-1 text-2xl font-semibold tracking-tight">{value}</span>
      <span className="mt-0.5 flex w-full items-center justify-between gap-2 text-xs text-muted-foreground">
        {sublabel}
        <ChevronRight className="size-3.5 opacity-0 transition-opacity group-hover:opacity-100 group-focus-visible:opacity-100" aria-hidden />
      </span>
    </button>
  )
}
