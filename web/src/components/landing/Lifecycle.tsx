import { cn } from '@/lib/utils'

const STAGES = [
  { name: 'Onboarding', body: 'Kickoff resets what sales promised before it becomes a surprise.' },
  { name: 'Implementation', body: 'Blockers, owners and an engaged sponsor decide whether go-live holds.' },
  { name: 'Adoption', body: 'Usage, support, sentiment and relationships, scored every day.' },
  { name: 'Expansion and advocacy', body: 'Fix before you sell, and never ask an unhappy customer for a favor.' },
  { name: 'Renewal', body: 'Commercial flags raise urgency 90 to 120 days out.' },
]

// Which model scores which stages: [first stage, last stage], 0-based and inclusive.
const MODELS = [
  { name: 'Launch health', span: [0, 1], tone: 'bg-primary/12 text-primary' },
  { name: 'Account health', span: [2, 4], tone: 'bg-foreground/[0.06] text-foreground' },
  { name: 'Expansion and advocacy readiness', span: [3, 3], tone: 'bg-tier-green-soft text-foreground' },
] as const

const COL = ['lg:col-start-1', 'lg:col-start-2', 'lg:col-start-3', 'lg:col-start-4', 'lg:col-start-5']
const END = ['lg:col-end-2', 'lg:col-end-3', 'lg:col-end-4', 'lg:col-end-5', 'lg:col-end-6']

export function Lifecycle() {
  return (
    <section className="mx-auto max-w-6xl px-5 py-16 sm:px-8 lg:py-24">
      <h2 className="max-w-2xl text-3xl leading-tight font-semibold tracking-[-0.02em] text-balance sm:text-[2.25rem]">
        The whole lifecycle, not just the renewal.
      </h2>
      <p className="mt-4 max-w-2xl text-lg leading-relaxed text-muted-foreground">
        Each stage is scored by the model built for it, and the Today page turns all of them into one ranked list for the morning.
      </p>
      <ol className="mt-12 grid gap-px overflow-hidden rounded-t-2xl border bg-border lg:grid-cols-5">
        {STAGES.map((s, i) => (
          <li key={s.name} className="bg-card p-5">
            <div className="tabular text-sm text-muted-foreground">Stage {i + 1}</div>
            <h3 className="mt-1 font-semibold tracking-tight">{s.name}</h3>
            <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{s.body}</p>
          </li>
        ))}
      </ol>
      <div className="grid gap-2 rounded-b-2xl border border-t-0 bg-card p-3 lg:grid-cols-5" aria-label="Which model applies where">
        {MODELS.map((m) => (
          <div
            key={m.name}
            className={cn('rounded-lg px-3 py-2 text-sm font-medium', m.tone, COL[m.span[0]], END[m.span[1]])}
          >
            {m.name}
            <span className="font-normal text-muted-foreground lg:hidden">
              : {STAGES[m.span[0]].name}
              {m.span[1] !== m.span[0] && ` to ${STAGES[m.span[1]].name}`}
            </span>
          </div>
        ))}
      </div>
    </section>
  )
}
