import { Link } from 'react-router'
import { Panel } from '@/components/PageHeader'
import { type Column, SortableTable } from '@/components/SortableTable'
import { money, monthDay } from '@/lib/format'
import type { PlanTask } from '@/lib/types'
import { EvidenceChips } from './TaskCard'

const COLUMNS: Column<PlanTask>[] = [
  {
    key: 'account', header: 'Account', sortBy: 'account', className: 'min-w-40',
    cell: (t) => (t.slug ? <Link to={`/app/accounts/${t.slug}`} className="font-medium hover:underline">{t.account}</Link> : t.account),
  },
  { key: 'type', header: 'Type', sortBy: 'category', cell: (t) => t.category },
  { key: 'todo', header: 'To do', className: 'min-w-64 whitespace-normal', cell: (t) => t.action },
  { key: 'why', header: 'Why', className: 'min-w-64 whitespace-normal text-muted-foreground', cell: (t) => t.why },
  { key: 'due', header: 'Due', sortBy: 'due', className: 'whitespace-nowrap', cell: (t) => (t.due ? monthDay(t.due) : '') },
  { key: 'arr', header: 'ARR', sortBy: 'arr', align: 'right', cell: (t) => money(t.arr) },
  { key: 'evidence', header: 'Evidence', cell: (t) => <EvidenceChips ids={t.evidence} account={t.slug ?? undefined} /> },
]

export function TaskTable({ title, description, tasks }: { title: string; description: string; tasks: PlanTask[] }) {
  if (!tasks.length) return null
  return (
    <Panel title={`${title} (${tasks.length})`} description={description} flush>
      <SortableTable rows={tasks} rowKey={(t) => t.id} columns={COLUMNS} />
    </Panel>
  )
}
