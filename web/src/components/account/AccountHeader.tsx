import { CalendarDays, Flag, Sparkles } from 'lucide-react'
import { Link } from 'react-router'
import { RiskBadge, TierBadge } from '@/components/TierBadge'
import { Button } from '@/components/ui/button'
import { useCopilot } from '@/copilot/context'
import { money, shortDate, weekdayDate } from '@/lib/format'
import type { AccountDetail } from '@/lib/types'

export const isPreLive = (d: AccountDetail) => d.score.model === 'Launch health'

/** The ask each account's primary button sends, same text as the Streamlit app. */
export function primaryAsk(d: AccountDetail): { label: string; ask: string } {
  const name = d.account.name
  return isPreLive(d)
    ? { label: 'Review this launch with Copilot', ask: `Review the ${name} launch: risks, blockers and what I should do this week` }
    : { label: 'Prep my QBR with Copilot', ask: `Prep me for my next QBR with ${name}` }
}

function Stat({ label, value, sub }: { label: string; value: React.ReactNode; sub: React.ReactNode }) {
  return (
    <div className="rounded-xl border bg-card px-4 py-3.5">
      <div className="text-sm text-muted-foreground">{label}</div>
      <div className="tabular mt-1 text-2xl font-semibold tracking-tight">{value}</div>
      <div className="mt-0.5 flex items-center gap-2 text-xs text-muted-foreground">{sub}</div>
    </div>
  )
}

export function AccountHeader({ d }: { d: AccountDetail }) {
  const copilot = useCopilot()
  const { account: a, score: s } = d
  const { label, ask } = primaryAsk(d)
  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div className="min-w-0">
          <Link to="/app/accounts" className="text-sm text-muted-foreground hover:text-foreground">
            Accounts
          </Link>
          <h1 className="mt-1 flex flex-wrap items-center gap-3 text-2xl font-semibold tracking-tight">
            {a.name}
            {s.at_risk && <RiskBadge />}
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">
            {a.industry}, {a.segment}, {a.plan} plan. Customer since {shortDate(a.start)}. Stage: {s.stage}.
          </p>
        </div>
        <Button onClick={() => copilot.ask(ask, { accountSlug: d.slug })} className="shrink-0 gap-1.5">
          <Sparkles /> {label}
        </Button>
      </div>

      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Stat label="ARR" value={money(a.arr)} sub={`${a.seats} seats`} />
        <Stat label="Renewal" value={shortDate(a.renewal)} sub={`in ${s.days_to_renewal} days`} />
        <Stat
          label={isPreLive(d) ? 'Launch health' : 'Health'}
          value={<>{s.score}<span className="text-base font-normal text-muted-foreground"> / 100</span></>}
          sub={<TierBadge tier={s.tier} className="text-xs" />}
        />
        <Stat label="Avg NPS score" value={d.avg_nps ?? 'n/a'} sub={`${d.nps.length} responses`} />
      </div>

      {(d.upcoming_meetings.length > 0 || s.commercial_flags.length > 0) && (
        <ul className="space-y-2">
          {d.upcoming_meetings.map((m) => (
            <li key={m.date + m.type} className="flex items-center gap-2.5 rounded-lg border border-primary/25 bg-primary/5 px-3.5 py-2.5 text-sm">
              <CalendarDays className="size-4 shrink-0 text-primary" aria-hidden />
              <span><span className="font-medium">Upcoming:</span> {m.type} on {weekdayDate(m.date)}</span>
            </li>
          ))}
          {s.commercial_flags.map((f) => (
            <li key={f} className="flex items-center gap-2.5 rounded-lg border border-tier-yellow/40 bg-tier-yellow-soft px-3.5 py-2.5 text-sm">
              <Flag className="size-4 shrink-0 text-tier-yellow" aria-hidden />
              {f}
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
