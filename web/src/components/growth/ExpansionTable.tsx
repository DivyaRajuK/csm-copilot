import { Link } from 'react-router'
import { GateBadge } from '@/components/GateBadge'
import { type Column, SortableTable } from '@/components/SortableTable'
import { money } from '@/lib/format'
import type { ExpansionRow } from '@/lib/types'

/** A 0-100 value as a number plus a thin bar. For scores with no tier (readiness). */
export function Meter({ value }: { value: number }) {
  return (
    <span className="inline-flex items-center gap-2">
      <span className="tabular w-7 text-right font-medium">{value}</span>
      <span className="h-1.5 w-14 overflow-hidden rounded-full bg-muted" aria-hidden>
        <span className="block h-full rounded-full bg-chart-1" style={{ width: `${Math.max(0, Math.min(100, value))}%` }} />
      </span>
    </span>
  )
}

export const EXPANSION_COLUMNS: Column<ExpansionRow>[] = [
  {
    key: 'name', header: 'Account', sortBy: 'name', className: 'min-w-44',
    cell: (r) => <Link to={`/app/accounts/${r.slug}`} className="font-medium hover:underline">{r.name}</Link>,
  },
  { key: 'gate', header: 'Gate', sortBy: 'gate', cell: (r) => <GateBadge gate={r.gate} /> },
  { key: 'score', header: 'Readiness', sortBy: 'score', cell: (r) => <Meter value={r.score ?? 0} /> },
  { key: 'health', header: 'Health', sortBy: 'health', align: 'right', cell: (r) => r.health },
  { key: 'arr', header: 'ARR', sortBy: 'arr', align: 'right', cell: (r) => money(r.arr) },
  { key: 'new', header: 'New (est.)', sortBy: 'est_new_arr', align: 'right', cell: (r) => money(r.est_new_arr) },
  { key: 'crm', header: 'In CRM', sortBy: 'crm_arr', align: 'right', cell: (r) => money(r.crm_arr) },
  {
    key: 'signals', header: 'Signals', className: 'min-w-60 whitespace-normal',
    cell: (r) => (
      <ul className="space-y-0.5">
        {r.signals.map((s) => (
          <li key={s.type}>
            <span className="font-medium">{s.type}:</span> {s.motion}
            {s.in_crm && <span className="text-muted-foreground"> ({s.in_crm})</span>}
          </li>
        ))}
      </ul>
    ),
  },
  { key: 'next', header: 'Next step', className: 'min-w-52 whitespace-normal text-muted-foreground', cell: (r) => r.gate_reason },
]


export function ExpansionTable({ rows }: { rows: ExpansionRow[] }) {
  return <SortableTable rows={rows} rowKey={(r) => r.slug} columns={EXPANSION_COLUMNS} empty="No accounts at these gates." />
}
