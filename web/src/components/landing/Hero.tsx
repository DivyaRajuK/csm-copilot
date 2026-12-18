import { Sparkles } from 'lucide-react'
import { Link } from 'react-router'
import { TierBadge } from '@/components/TierBadge'
import { buttonVariants } from '@/components/ui/button'
import { GITHUB_URL } from '@/config'
import { CitationChip } from '@/copilot/CitationChip'
import { useAccounts } from '@/lib/api'
import { money } from '@/lib/format'

const SLUG = 'riverbend-health'

/** The product's thesis in one card: the rules give a score, Copilot gives the read, with sources you can open. */
function ScoreVersusRead() {
  const { data } = useAccounts()
  const a = data?.find((r) => r.slug === SLUG)
  return (
    <figure className="rounded-2xl border bg-card shadow-[0_1px_2px_rgba(16,24,40,0.04),0_12px_32px_-12px_rgba(16,24,40,0.12)]">
      <div className="flex items-start justify-between gap-4 border-b px-5 py-4">
        <div>
          <Link to={`/app/accounts/${SLUG}`} className="font-semibold hover:underline">
            Riverbend Health
          </Link>
          <p className="mt-0.5 text-sm text-muted-foreground">
            {a ? `${money(a.arr)} ARR, renews in ${a.days_to_renewal} days` : 'Regional hospital network'}
          </p>
        </div>
        <div className="text-right">
          <div className="tabular text-4xl leading-none font-semibold tracking-tight">{a?.score ?? '··'}</div>
          <div className="mt-1.5 flex justify-end">{a ? <TierBadge tier={a.tier} className="text-xs" /> : <span className="text-xs">&nbsp;</span>}</div>
        </div>
      </div>
      <div className="px-5 py-4">
        <div className="flex items-center gap-1.5 text-xs font-medium text-primary">
          <Sparkles className="size-3.5" aria-hidden /> Copilot's read
        </div>
        <p className="mt-2 text-[0.95rem] leading-relaxed">
          Green isn't the same as safe. A new CFO started in October and is reviewing all vendor spend
          <CitationChip refId="note 2026-10-21" account={SLUG} />, and the open P2 on the EHR feed
          <CitationChip refId="T-5101" account={SLUG} /> is the first thing she'll hear about. Lead the QBR with measured ROI, and ask
          Dana for the CFO intro.
        </p>
      </div>
      <figcaption className="border-t px-5 py-3 text-xs text-muted-foreground">
        The score comes from rules in code. The read comes from the agent, and every claim links to its record: click one.
      </figcaption>
    </figure>
  )
}

export function Hero() {
  return (
    <section className="mx-auto grid max-w-6xl gap-12 px-5 pt-10 pb-16 sm:px-8 sm:pt-16 lg:grid-cols-[1.1fr_1fr] lg:items-center lg:gap-16 lg:pb-24">
      <div>
        <h1 className="text-[2.35rem] leading-[1.08] font-semibold tracking-[-0.03em] text-balance sm:text-5xl lg:text-[3.5rem]">
          An AI chief of staff for Customer Success Managers.
        </h1>
        <p className="mt-5 max-w-xl text-lg leading-relaxed text-muted-foreground text-pretty">
          It reads usage, support, NPS, stakeholder and CRM data across a book of accounts, scores health with rules you can audit,
          and drafts the QBR prep, save plan or escalation, citing every claim.
        </p>
        <div className="mt-8 flex flex-wrap gap-3">
          <Link to="/app/today" className={buttonVariants({ size: 'lg', className: 'h-11 px-5 text-[0.95rem]' })}>
            Open the live demo
          </Link>
          <a href={GITHUB_URL} target="_blank" rel="noreferrer noopener" className={buttonVariants({ size: 'lg', variant: 'outline', className: 'h-11 bg-card px-5 text-[0.95rem]' })}>
            View on GitHub
          </a>
        </div>
        <p className="mt-4 text-sm text-muted-foreground">No sign-up. The dashboards need no key; chat uses your own.</p>
      </div>
      <ScoreVersusRead />
    </section>
  )
}
