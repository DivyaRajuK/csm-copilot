import { CircleDot, Sparkles } from 'lucide-react'
import { Link } from 'react-router'
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import { CitationChip } from '@/copilot/CitationChip'
import { useCopilot } from '@/copilot/context'
import { splitCitations } from '@/lib/citations'
import { cn } from '@/lib/utils'
import type { PlanTask } from '@/lib/types'
import { CATEGORY_ICON } from './categories'

/** Evidence ids: ones with a record behind them open it; the rest are plain labels. */
export function EvidenceChips({ ids, account }: { ids: string[]; account?: string }) {
  return (
    <span className="inline-flex flex-wrap items-center gap-1">
      {ids.map((e) => {
        const parts = splitCitations(`[${e}]`)
        return parts.length === 1 && parts[0].kind === 'cite' ? (
          <CitationChip key={e} refId={e} account={account} />
        ) : (
          <span key={e} className="rounded border bg-muted/60 px-1.5 text-[0.7rem] leading-5 text-muted-foreground tabular">
            {e}
          </span>
        )
      })}
    </span>
  )
}

/** One must-do task: tick it off, see why, or have Copilot draft it. */
export function TaskCard({ task, done, onToggle }: { task: PlanTask; done: boolean; onToggle: () => void }) {
  const copilot = useCopilot()
  const Icon = CATEGORY_ICON[task.category] ?? CircleDot
  const id = `task-${task.id}`
  return (
    <li className={cn('flex gap-3 rounded-xl border bg-card px-4 py-3.5 transition-colors', done && 'bg-muted/40')}>
      <Checkbox id={id} checked={done} onCheckedChange={onToggle} className="mt-0.5" aria-describedby={`${id}-why`} />
      <div className="min-w-0 flex-1">
        <label htmlFor={id} className={cn('cursor-pointer font-medium', done && 'text-muted-foreground line-through')}>
          {task.action}
        </label>
        <div className="mt-0.5 text-sm">
          {task.slug ? (
            <Link to={`/app/accounts/${task.slug}`} className="text-primary hover:underline">{task.account}</Link>
          ) : (
            task.account
          )}
        </div>
        <p id={`${id}-why`} className="mt-1.5 flex flex-wrap items-center gap-x-2 gap-y-1 text-sm text-muted-foreground">
          <span className="inline-flex items-center gap-1 text-foreground/80">
            <Icon className="size-3.5" aria-hidden /> {task.category}
          </span>
          <span>{task.why}</span>
          <EvidenceChips ids={task.evidence} account={task.slug ?? undefined} />
        </p>
      </div>
      {task.ask && (
        <Button variant="outline" size="sm" className="shrink-0 gap-1.5 self-start" onClick={() => copilot.ask(task.ask!, { accountSlug: task.slug ?? undefined })}>
          <Sparkles /> Draft it
        </Button>
      )}
    </li>
  )
}
