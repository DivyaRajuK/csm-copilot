import { ChevronRight } from 'lucide-react'
import { Link } from 'react-router'
import { TierBadge } from '@/components/TierBadge'
import { useAccounts } from '@/lib/api'

const TRAPS = [
  {
    slug: 'riverbend-health',
    title: 'Green, not safe',
    says: 'Healthy: strong usage, good NPS, an expansion deal in CRM.',
    sees: "A new CFO is reviewing all vendor spend and hasn't met you, and the renewal hasn't been started.",
  },
  {
    slug: 'larkspur-university',
    title: 'Yellow, just the term break',
    says: 'Usage dropped, so the account slips to Yellow.',
    sees: "The notes explain it as the normal end-of-term dip. A good CSM doesn't escalate that.",
  },
  {
    slug: 'halcyon-logistics',
    title: 'The champion left',
    says: 'Red: usage down 25%, no champion or exec sponsor, renewal 54 days out.',
    sees: "The support queue is clean, so there's nothing to fix in the product. The save play is a new champion, starting with the interim VP.",
  },
  {
    slug: 'lumen-ridge-insurance',
    title: 'On time, off track',
    says: 'Every launch milestone is on schedule.',
    sees: "The exec sponsor hasn't joined a sync since kickoff, and the team is building to the sales deck's goals, not his.",
  },
  {
    slug: 'copperleaf-retail-group',
    title: 'Who to escalate to',
    says: 'Red: go-live has slipped 135 days.',
    sees: "The POS integration has been blocked by the customer's IT team for 41 days. The question is who to escalate to, and how.",
  },
]

export function Traps() {
  const { data } = useAccounts()
  return (
    <section id="traps" className="scroll-mt-14 border-y bg-card">
      <div className="mx-auto max-w-6xl px-5 py-16 sm:px-8 lg:py-24">
        <h2 className="max-w-2xl text-3xl leading-tight font-semibold tracking-[-0.02em] text-balance sm:text-[2.25rem]">
          Where the number isn't the answer.
        </h2>
        <p className="mt-4 max-w-2xl text-lg leading-relaxed text-muted-foreground">
          The data has traps built in: accounts where the score alone points a CSM the wrong way, or stops short of what to do. Open
          any of them in the demo and ask Copilot about it.
        </p>
        <ul className="mt-10 divide-y border-y">
          {TRAPS.map((t) => {
            const a = data?.find((r) => r.slug === t.slug)
            return (
              <li key={t.slug}>
                <Link
                  to={`/app/accounts/${t.slug}`}
                  className="group grid gap-x-8 gap-y-3 py-6 transition-colors hover:bg-muted/40 focus-visible:bg-muted/40 focus-visible:outline-none sm:grid-cols-[11rem_1fr_1fr_1.25rem] sm:items-start sm:px-3"
                >
                  <div className="flex items-baseline gap-3 sm:block">
                    <div className="font-semibold">{a?.name ?? t.slug}</div>
                    <div className="mt-1 flex items-center gap-2 text-sm">
                      <span className="tabular text-2xl font-semibold tracking-tight">{a?.score ?? ''}</span>
                      {a && <TierBadge tier={a.tier} className="text-xs" />}
                    </div>
                    {a && <div className="mt-1 hidden text-xs text-muted-foreground sm:block">{a.model}</div>}
                  </div>
                  <div>
                    <div className="text-sm text-muted-foreground">The score says</div>
                    <p className="mt-1 leading-relaxed">{t.says}</p>
                  </div>
                  <div>
                    <div className="text-sm font-medium text-primary">{t.title}</div>
                    <p className="mt-1 leading-relaxed">{t.sees}</p>
                  </div>
                  <ChevronRight className="hidden size-5 self-center text-muted-foreground transition-transform group-hover:translate-x-0.5 sm:block" aria-hidden />
                </Link>
              </li>
            )
          })}
        </ul>
      </div>
    </section>
  )
}
