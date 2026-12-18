import { useState } from 'react'
import { useNavigate } from 'react-router'
import { KpiCard } from '@/components/KpiCard'
import { type KpiKind, KpiDetailSheet } from '@/components/KpiDetailSheet'
import { PageHeader, Panel } from '@/components/PageHeader'
import { QueryState } from '@/components/QueryState'
import { SortableTable } from '@/components/SortableTable'
import { pick } from '@/components/accountColumns'
import { ArrByAccountChart } from '@/components/charts/ArrByAccountChart'
import { usePortfolio } from '@/lib/api'
import { money } from '@/lib/format'

const KPI_ORDER: KpiKind[] = ['book', 'arr_at_risk', 'accounts_at_risk', 'renewing_90', 'expansion']

export function PortfolioPage() {
  const query = usePortfolio()
  const navigate = useNavigate()
  const [open, setOpen] = useState<KpiKind | null>(null)

  return (
    <>
      <PageHeader title="Portfolio" description="Health, risk and renewals across the whole book. Open any number to see what's behind it." />
      <QueryState query={query}>
        {(p) => (
          <div className="space-y-6">
            <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-5">
              {KPI_ORDER.map((kind) => {
                const k = p.kpis[kind]
                const value = kind === 'accounts_at_risk' ? String(k.value) : money(k.value)
                const sublabel = kind === 'expansion' ? `new, ${money(k.crm_arr ?? 0)} in CRM` : k.sublabel
                return <KpiCard key={kind} label={k.label} value={value} sublabel={sublabel} onOpen={() => setOpen(kind)} />
              })}
            </div>

            <Panel
              title="Account health"
              description="Rules-based score out of 100: adoption 25, usage trend 20, breadth 10, support 15, sentiment 15, relationship 15. Accounts not live yet (onboarding, implementation) get Launch Health instead: schedule 25, milestones 20, blockers 20, engagement 20, scope alignment 15. Green ≥ 75, Yellow 55–74, Red < 55."
              flush
            >
              <SortableTable
                  rows={p.accounts}
                  rowKey={(r) => r.slug}
                  initialSort={{ key: 'score', dir: 'asc' }}
                  onRowClick={(r) => navigate(`/app/accounts/${r.slug}`)}
                  columns={pick('name', 'stage', 'arr', 'health', 'tier', 'days', 'concern')}
                />
            </Panel>

            <Panel title="Where the ARR sits" description="ARR by account, colored by health tier. Hover a bar for details; click one to open the account.">
              <ArrByAccountChart accounts={p.accounts} />
            </Panel>

            <KpiDetailSheet kind={open} portfolio={p} onClose={() => setOpen(null)} />
          </div>
        )}
      </QueryState>
    </>
  )
}
