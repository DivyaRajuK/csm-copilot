import { Link } from 'react-router'
import { type Column, SortableTable } from '@/components/SortableTable'
import { TierBadge } from '@/components/TierBadge'
import type { BenchRow } from '@/lib/types'
import { Meter } from './ExpansionTable'

const COLUMNS: Column<BenchRow>[] = [
  {
    key: 'name', header: 'Account', sortBy: 'name', className: 'min-w-44',
    cell: (r) => <Link to={`/app/accounts/${r.slug}`} className="font-medium hover:underline">{r.name}</Link>,
  },
  {
    key: 'health', header: 'Health', sortBy: 'health',
    cell: (r) => <span className="inline-flex items-center gap-2"><span className="tabular w-6 text-right">{r.health}</span><TierBadge tier={r.tier} className="text-xs" /></span>,
  },
  {
    key: 'ask', header: 'Best ask',
    cell: (r) => <span className={r.best ? 'font-medium' : 'text-muted-foreground'}>{r.summary.ask}</span>,
  },
  { key: 'contact', header: 'Contact', cell: (r) => r.summary.contact ?? '' },
  { key: 'readiness', header: 'Readiness', cell: (r) => (r.best ? <Meter value={r.summary.readiness} /> : '') },
  { key: 'logo', header: 'Logo rights', sortBy: 'logo_rights', cell: (r) => r.logo_rights },
  { key: 'guardrail', header: 'Guardrail or why not', className: 'min-w-72 whitespace-normal text-muted-foreground', cell: (r) => r.summary.guardrail },
]

export function AdvocateTable({ rows }: { rows: BenchRow[] }) {
  return <SortableTable rows={rows} rowKey={(r) => r.slug} columns={COLUMNS} />
}
