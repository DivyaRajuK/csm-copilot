import { Panel } from '@/components/PageHeader'
import { type Column, SortableTable } from '@/components/SortableTable'
import { shortDate } from '@/lib/format'
import { cn } from '@/lib/utils'
import type { AccountDetail, Milestone } from '@/lib/types'

const STATUS: Record<string, string> = {
  Done: 'bg-tier-green-soft text-foreground',
  Blocked: 'bg-tier-red-soft text-foreground',
  'In progress': 'bg-primary/10 text-foreground',
}

const COLUMNS: Column<Milestone>[] = [
  { key: 'id', header: 'Milestone', sortBy: 'milestone_id', className: 'tabular text-muted-foreground', cell: (m) => m.milestone_id },
  { key: 'phase', header: 'Phase', sortBy: 'phase', cell: (m) => m.phase },
  { key: 'name', header: 'Name', sortBy: 'name', className: 'min-w-40 whitespace-normal font-medium', cell: (m) => m.name },
  { key: 'owner', header: 'Owner', sortBy: 'owner_contact', className: 'min-w-36 whitespace-normal', cell: (m) => `${m.owner_contact} (${m.owner_side})` },
  { key: 'base', header: 'Due (baseline)', sortBy: 'baseline_due', className: 'whitespace-nowrap', cell: (m) => shortDate(m.baseline_due) },
  {
    key: 'due', header: 'Due (now)', sortBy: 'due', className: 'whitespace-nowrap',
    cell: (m) => <span className={cn(m.due !== m.baseline_due && 'font-medium')}>{shortDate(m.due)}</span>,
  },
  {
    key: 'status', header: 'Status', sortBy: 'status',
    cell: (m) => <span className={cn('rounded-full px-2 py-0.5 text-xs font-medium whitespace-nowrap', STATUS[m.status] ?? 'bg-muted text-muted-foreground')}>{m.status}</span>,
  },
  { key: 'blocker', header: 'Blocker', className: 'min-w-48 max-w-72 whitespace-normal text-muted-foreground', cell: (m) => m.blocker ?? '' },
]

export function LaunchPlan({ d }: { d: AccountDetail }) {
  const lc = d.score.launch
  if (!d.milestones) return null
  return (
    <Panel
      title="Launch plan"
      description={
        lc && (
          <>
            Go-live agreed at kickoff: {lc.baseline_go_live ? shortDate(lc.baseline_go_live) : 'not set'}. Forecast:{' '}
            {lc.forecast_go_live ? shortDate(lc.forecast_go_live) : 'not set'} ({lc.go_live_slip_days ?? 0} days of slip).
          </>
        )
      }
      flush
    >
      <SortableTable rows={d.milestones} rowKey={(m) => m.milestone_id} initialSort={{ key: 'due', dir: 'asc' }} columns={COLUMNS} empty="No milestones yet." />
    </Panel>
  )
}
