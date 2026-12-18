import { TrendingDown } from 'lucide-react'
import { Link, useSearchParams } from 'react-router'
import { PageHeader, Panel } from '@/components/PageHeader'
import { QueryState } from '@/components/QueryState'
import { AdvocateTable } from '@/components/growth/AdvocateTable'
import { ExpansionTable } from '@/components/growth/ExpansionTable'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { useAdvocates, useExpansion } from '@/lib/api'
import { money } from '@/lib/format'
import { cn } from '@/lib/utils'
import type { Gate } from '@/lib/types'

const GATES: Gate[] = ['Ready', 'Nurture', 'Not now']
const DEFAULT_GATES: Gate[] = ['Ready', 'Nurture']

function gatesFrom(params: URLSearchParams): Gate[] {
  const raw = params.get('gates')
  return raw === null ? DEFAULT_GATES : (raw.split(',').filter((g) => GATES.includes(g as Gate)) as Gate[])
}

function Stat({ label, value, sub }: { label: string; value: string; sub: string }) {
  return (
    <div className="rounded-xl border bg-card px-4 py-3.5">
      <div className="text-sm text-muted-foreground">{label}</div>
      <div className="tabular mt-1 text-2xl font-semibold tracking-tight">{value}</div>
      <div className="mt-0.5 text-xs text-muted-foreground">{sub}</div>
    </div>
  )
}

function ExpansionTab() {
  const query = useExpansion()
  const [params, setParams] = useSearchParams()
  const selected = gatesFrom(params)

  const toggle = (g: Gate) =>
    setParams((p) => {
      // Gates live in the URL so a filtered view can be shared or reloaded.
      const now = gatesFrom(p)
      const next = now.includes(g) ? now.filter((x) => x !== g) : [...now, g]
      const q = new URLSearchParams(p)
      q.set('gates', GATES.filter((x) => next.includes(x)).join(','))
      return q
    }, { replace: true })

  return (
    <QueryState query={query}>
      {(e) => {
        const rows = e.rows.filter((r) => selected.length === 0 || selected.includes(r.gate))
        return (
          <div className="space-y-5">
            <div className="grid gap-3 sm:grid-cols-3">
              <Stat label="Ready now (new ARR, est.)" value={money(e.totals.ready.new_arr)} sub={`${e.totals.ready.accounts} accounts`} />
              <Stat label="After a fix (new ARR, est.)" value={money(e.totals.nurture.new_arr)} sub={`${e.totals.nurture.accounts} accounts`} />
              <Stat label="Already in CRM" value={money(e.totals.crm_arr)} sub="open expansion opportunities" />
            </div>
            <Panel
              title="Expansion pipeline"
              description="Expansion Readiness = signals 40 + relationship 25 + timing 20 − friction up to 15. Gate: Not now if at risk, Red or the renewal is at risk; Nurture if something must be fixed first; Ready otherwise. Sizes use a fictional price book."
              actions={
                <div className="flex shrink-0 gap-1" role="group" aria-label="Show gates">
                  {GATES.map((g) => (
                    <button
                      key={g}
                      type="button"
                      aria-pressed={selected.includes(g)}
                      onClick={() => toggle(g)}
                      className={cn(
                        'h-7 rounded-full border px-3 text-xs font-medium transition-colors',
                        selected.includes(g) ? 'border-primary/40 bg-primary/10 text-foreground' : 'text-muted-foreground hover:text-foreground',
                      )}
                    >
                      {g}
                    </button>
                  ))}
                </div>
              }
              flush
            >
              <ExpansionTable rows={rows} />
            </Panel>
            {e.contraction.length > 0 && (
              <Panel title="Contraction risks" description="Signals that the account may shrink at renewal.">
                <ul className="space-y-2.5 text-sm">
                  {e.contraction.map((c) => (
                    <li key={c.slug + c.type} className="flex gap-2">
                      <TrendingDown className="mt-0.5 size-4 shrink-0 text-tier-yellow" aria-hidden />
                      <span>
                        <Link to={`/app/accounts/${c.slug}`} className="font-medium hover:underline">{c.name}</Link>
                        <span className="text-muted-foreground">, {c.type}:</span> {c.detail}
                      </span>
                    </li>
                  ))}
                </ul>
              </Panel>
            )}
          </div>
        )
      }}
    </QueryState>
  )
}

function AdvocatesTab() {
  const query = useAdvocates()
  return (
    <QueryState query={query}>
      {(rows) => (
        <Panel
          title="Advocate bench"
          description="Review < Reference call < Case study, each with a higher bar. Never put forward: at risk or Red, open P1, renewal at risk or in negotiation, not live, opted out, or asked in the last 90 days."
          flush
        >
          <AdvocateTable rows={rows} />
        </Panel>
      )}
    </QueryState>
  )
}

export function GrowthPage() {
  const [params, setParams] = useSearchParams()
  const tab = params.get('tab') === 'advocates' ? 'advocates' : 'expansion'
  return (
    <>
      <PageHeader
        title="Growth"
        description="Fix before you sell, and never ask an unhappy customer for a favor. Signals, gates and guardrails are rules computed from the data; Copilot writes the business case and the asks."
      />
      <Tabs
        value={tab}
        onValueChange={(v) => setParams((p) => {
          const q = new URLSearchParams(p)
          if (v === 'advocates') q.set('tab', 'advocates')
          else q.delete('tab')
          return q
        }, { replace: true })}
      >
        <TabsList className="mb-5">
          <TabsTrigger value="expansion">Expansion pipeline</TabsTrigger>
          <TabsTrigger value="advocates">Advocate bench</TabsTrigger>
        </TabsList>
        <TabsContent value="expansion"><ExpansionTab /></TabsContent>
        <TabsContent value="advocates"><AdvocatesTab /></TabsContent>
      </Tabs>
    </>
  )
}
