import { ChevronRight, CircleAlert, CircleCheck, Flag } from 'lucide-react'
import type { ReactNode } from 'react'
import { Link } from 'react-router'
import { type Column, SortableTable } from '@/components/SortableTable'
import { TierBadge } from '@/components/TierBadge'
import { pick } from '@/components/accountColumns'
import { GateBadge } from '@/components/GateBadge'
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import { money, pct, shortDate } from '@/lib/format'
import type { AccountScore, ExpansionRow, Portfolio, RenewingAccount } from '@/lib/types'

export type KpiKind = keyof Portfolio['kpis']

const shareColumn = (total: number): Column<AccountScore> => ({
  key: 'share', header: 'Share of book', sortBy: 'arr', align: 'right', cell: (r) => pct(r.arr / total),
})

function SmallTable({ rows }: { rows: { label: ReactNode; arr: number }[] }) {
  return (
    <table className="w-full text-sm">
      <tbody>
        {rows.map((r, i) => (
          <tr key={i} className="border-b last:border-0">
            <td className="py-1.5">{r.label}</td>
            <td className="tabular py-1.5 text-right">{money(r.arr)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

function Drivers({ a }: { a: AccountScore }) {
  return (
    <ul className="space-y-1.5 text-sm">
      {a.commercial_flags.map((f) => (
        <li key={f} className="flex gap-2"><Flag className="mt-0.5 size-4 shrink-0 text-tier-red" aria-label="Commercial flag" />{f}</li>
      ))}
      {a.negative_drivers.map((d) => (
        <li key={d} className="flex gap-2"><CircleAlert className="mt-0.5 size-4 shrink-0 text-tier-yellow" aria-label="Concern" />{d}</li>
      ))}
      {a.positive_drivers.map((d) => (
        <li key={d} className="flex gap-2"><CircleCheck className="mt-0.5 size-4 shrink-0 text-tier-green" aria-label="Strength" />{d}</li>
      ))}
    </ul>
  )
}

export const EXPANSION_COLUMNS: Column<ExpansionRow>[] = [
  {
    key: 'name', header: 'Account', sortBy: 'name', className: 'min-w-44',
    cell: (r) => <Link to={`/app/accounts/${r.slug}`} className="font-medium hover:underline">{r.name}</Link>,
  },
  { key: 'gate', header: 'Gate', sortBy: 'gate', cell: (r) => <GateBadge gate={r.gate} /> },
  { key: 'score', header: 'Readiness', sortBy: 'score', align: 'right', cell: (r) => r.score ?? 0 },
  { key: 'health', header: 'Health', sortBy: 'health', align: 'right', cell: (r) => r.health },
  { key: 'arr', header: 'ARR', sortBy: 'arr', align: 'right', cell: (r) => money(r.arr) },
  { key: 'new', header: 'New ARR (est.)', sortBy: 'est_new_arr', align: 'right', cell: (r) => money(r.est_new_arr) },
  { key: 'crm', header: 'In CRM', sortBy: 'crm_arr', align: 'right', cell: (r) => money(r.crm_arr) },
  {
    key: 'signals', header: 'Signals', className: 'min-w-72 whitespace-normal',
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
  { key: 'next', header: 'Next step', className: 'min-w-64 whitespace-normal text-muted-foreground', cell: (r) => r.gate_reason },
]

function Body({ kind, p }: { kind: KpiKind; p: Portfolio }) {
  const total = p.total_arr
  const risky = p.accounts.filter((a) => a.at_risk)
  const k = p.kpis[kind]

  switch (kind) {
    case 'book':
      return (
        <Section title={`Book ARR, ${money(total)} across ${p.accounts.length} accounts`}>
          <div className="mb-5 grid gap-5 sm:grid-cols-2">
            <div>
              <h3 className="mb-1 text-sm text-muted-foreground">ARR by segment</h3>
              <SmallTable rows={p.arr_by_segment.map((r) => ({ label: r.segment, arr: r.arr }))} />
            </div>
            <div>
              <h3 className="mb-1 text-sm text-muted-foreground">ARR by health tier</h3>
              <SmallTable rows={p.arr_by_tier.map((r) => ({ label: <TierBadge tier={r.tier} />, arr: r.arr }))} />
            </div>
          </div>
          <SortableTable
            rows={p.accounts}
            rowKey={(r) => r.slug}
            initialSort={{ key: 'arr', dir: 'desc' }}
            columns={[...pick('name', 'stage', 'segment', 'arr'), shareColumn(total), ...pick('health', 'renewal', 'days')]}
          />
        </Section>
      )
    case 'arr_at_risk':
      return (
        <Section
          title={`ARR at risk, ${money(k.value)} (${k.sublabel})`}
          caption="Largest exposure first. At risk = Red, Yellow renewing within 120 days, or a downgrade or competitive signal (Launch Health rules for accounts not live yet)."
        >
          <SortableTable
            rows={risky}
            rowKey={(r) => r.slug}
            initialSort={{ key: 'arr', dir: 'desc' }}
            columns={[...pick('name', 'arr'), shareColumn(total), ...pick('health', 'days'), { ...pick('concern')[0], header: 'Why' }]}
          />
        </Section>
      )
    case 'accounts_at_risk':
      return (
        <Section title={`Accounts at risk, ${risky.length} of ${p.accounts.length}`} caption="Lowest health first. Open an account to see everything behind its score.">
          <div className="divide-y rounded-lg border">
            {[...risky].sort((a, b) => a.score - b.score).map((a) => (
              <details key={a.slug} className="group px-4 py-3">
                <summary className="flex cursor-pointer list-none flex-wrap items-center gap-x-3 gap-y-1 [&::-webkit-details-marker]:hidden">
                  <ChevronRight className="size-4 text-muted-foreground transition-transform group-open:rotate-90" aria-hidden />
                  <TierBadge tier={a.tier} className="w-16" />
                  <span className="font-medium">{a.name}</span>
                  <span className="tabular text-sm text-muted-foreground">
                    {a.score}/100, {money(a.arr)}, renews {shortDate(a.renewal)} ({a.days_to_renewal} days)
                  </span>
                </summary>
                <div className="mt-3 pl-7">
                  <Drivers a={a} />
                  <Link to={`/app/accounts/${a.slug}`} className="mt-3 inline-block text-sm text-primary hover:underline">
                    Open {a.name}
                  </Link>
                </div>
              </details>
            ))}
          </div>
        </Section>
      )
    case 'renewing_90':
      return (
        <Section title={`Renewing in the next 90 days, ${money(k.value)} across ${p.renewing.length} accounts`}>
          <SortableTable<RenewingAccount>
            rows={p.renewing}
            rowKey={(r) => r.slug}
            initialSort={{ key: 'days_to_renewal', dir: 'asc' }}
            columns={[
              ...(pick('name', 'arr', 'health', 'renewal', 'days') as Column<RenewingAccount>[]),
              { key: 'crm', header: 'CRM stage', sortBy: 'crm_stage', cell: (r) => r.crm_stage },
              {
                key: 'flags', header: 'Flags', className: 'min-w-64 whitespace-normal text-muted-foreground',
                cell: (r) => r.commercial_flags.filter((f) => !f.startsWith('Renewal in')).join('; '),
              },
            ]}
          />
        </Section>
      )
    case 'expansion':
      return (
        <Section
          title={`Expansion pipeline, ${money(k.value)} new, ${money(k.crm_arr ?? 0)} in CRM`}
          caption="Ready and Nurture accounts. New = signals no CRM opportunity covers yet; estimates from a fictional price book. Nurture accounts need a fix before anyone sells."
        >
          <SortableTable rows={p.expansion} rowKey={(r) => r.slug} columns={EXPANSION_COLUMNS} />
        </Section>
      )
  }
}

function Section({ title, caption, children }: { title: string; caption?: string; children: ReactNode }) {
  return (
    <>
      <SheetHeader className="border-b px-6 py-5">
        <SheetTitle className="text-lg">{title}</SheetTitle>
        {caption && <SheetDescription className="max-w-2xl">{caption}</SheetDescription>}
      </SheetHeader>
      <div className="overflow-y-auto px-6 pt-5 pb-8">{children}</div>
    </>
  )
}

export function KpiDetailSheet({ kind, portfolio, onClose }: { kind: KpiKind | null; portfolio: Portfolio; onClose: () => void }) {
  return (
    <Sheet open={kind !== null} onOpenChange={(o) => !o && onClose()}>
      <SheetContent side="right" className="w-full! gap-0 sm:max-w-[min(72rem,92vw)]!">
        {kind && <Body kind={kind} p={portfolio} />}
      </SheetContent>
    </Sheet>
  )
}
