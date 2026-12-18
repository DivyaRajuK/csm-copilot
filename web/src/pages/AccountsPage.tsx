import { Search } from 'lucide-react'
import { useMemo } from 'react'
import { useNavigate, useSearchParams } from 'react-router'
import { PageHeader } from '@/components/PageHeader'
import { QueryState } from '@/components/QueryState'
import { SortableTable } from '@/components/SortableTable'
import { pick } from '@/components/accountColumns'
import { Checkbox } from '@/components/ui/checkbox'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { useAccounts } from '@/lib/api'
import { type AccountFilter, filterAccounts } from '@/lib/filters'
import type { AccountScore } from '@/lib/types'

const ALL = 'all'

function FilterSelect({ label, value, options, onChange }: {
  label: string
  value: string
  options: string[]
  onChange: (v: string) => void
}) {
  const items = [{ value: ALL, label }, ...options.map((o) => ({ value: o, label: o }))]
  return (
    <Select items={items} value={value || ALL} onValueChange={(v) => onChange(v === ALL || v == null ? '' : String(v))}>
      <SelectTrigger className="h-8 min-w-36" aria-label={label}>
        <SelectValue />
      </SelectTrigger>
      <SelectContent>
        {items.map((i) => (
          <SelectItem key={i.value} value={i.value}>
            {i.label}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  )
}

const uniq = (rows: AccountScore[], k: 'stage' | 'segment') => [...new Set(rows.map((r) => r[k]))].sort()

export function AccountsPage() {
  const query = useAccounts()
  const navigate = useNavigate()
  const [params, setParams] = useSearchParams()
  // Filters live in the URL so a filtered list can be shared or reloaded.
  const f: AccountFilter = {
    q: params.get('q') ?? '',
    stage: params.get('stage') ?? '',
    segment: params.get('segment') ?? '',
    tier: params.get('tier') ?? '',
    atRisk: params.get('risk') === '1',
  }
  const set = (key: string, value: string) =>
    setParams(
      (prev) => {
        const next = new URLSearchParams(prev)
        if (value) next.set(key, value)
        else next.delete(key)
        return next
      },
      { replace: true },
    )

  const rows = useMemo(() => filterAccounts(query.data ?? [], f), [query.data, f.q, f.stage, f.segment, f.tier, f.atRisk]) // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <>
      <PageHeader title="Accounts" description="Every account in the book. Search, filter, then open one for its full picture." />
      <QueryState query={query}>
        {(all) => (
          <div className="rounded-xl border bg-card">
            <div className="flex flex-wrap items-center gap-2 border-b p-3">
              <label className="relative w-full sm:w-64">
                <span className="sr-only">Search accounts</span>
                <Search className="pointer-events-none absolute top-1/2 left-2.5 size-4 -translate-y-1/2 text-muted-foreground" />
                <Input value={f.q} onChange={(e) => set('q', e.target.value)} placeholder="Search accounts" className="h-8 pl-8" />
              </label>
              <FilterSelect label="All stages" value={f.stage!} options={uniq(all, 'stage')} onChange={(v) => set('stage', v)} />
              <FilterSelect label="All segments" value={f.segment!} options={uniq(all, 'segment')} onChange={(v) => set('segment', v)} />
              <FilterSelect label="All tiers" value={f.tier!} options={['Green', 'Yellow', 'Red']} onChange={(v) => set('tier', v)} />
              <label className="flex h-8 items-center gap-2 px-2 text-sm">
                <Checkbox checked={f.atRisk} onCheckedChange={(c) => set('risk', c ? '1' : '')} />
                At risk only
              </label>
              <span className="ml-auto text-sm text-muted-foreground tabular" aria-live="polite">
                {rows.length} of {all.length}
              </span>
            </div>
            <SortableTable
              rows={rows}
              rowKey={(r) => r.slug}
              initialSort={{ key: 'name', dir: 'asc' }}
              onRowClick={(r) => navigate(`/app/accounts/${r.slug}`)}
              columns={pick('name', 'stage', 'segment', 'arr', 'health', 'tier', 'renewal', 'days')}
              empty="No accounts match these filters."
            />
          </div>
        )}
      </QueryState>
    </>
  )
}
