const SYSTEMS = [
  { name: 'Product usage', holds: 'Who logs in, which features stick, how many seats sit unused.' },
  { name: 'Support desk', holds: 'Open tickets, their priority, and how long they have been open.' },
  { name: 'Surveys', holds: 'NPS scores and what people wrote next to them.' },
  { name: 'CRM', holds: 'Renewal dates, open deals, and the sales handoff.' },
  { name: 'Call notes', holds: 'What the customer actually said, and who has gone quiet.' },
]

export function Problem() {
  return (
    <section className="border-y bg-card">
      <div className="mx-auto grid max-w-6xl gap-10 px-5 py-16 sm:px-8 lg:grid-cols-[1fr_1.2fr] lg:gap-16 lg:py-20">
        <div>
          <h2 className="text-3xl leading-tight font-semibold tracking-[-0.02em] text-balance sm:text-[2.25rem]">
            Before every QBR, a CSM opens five systems.
          </h2>
          <p className="mt-4 max-w-md text-lg leading-relaxed text-muted-foreground">
            Stitching them together takes the morning. Deciding what it means is the job. Copilot does the first, so you can spend the
            morning on the second.
          </p>
        </div>
        <dl className="divide-y border-y">
          {SYSTEMS.map((s) => (
            <div key={s.name} className="grid gap-1 py-3.5 sm:grid-cols-[9rem_1fr] sm:gap-6">
              <dt className="font-medium">{s.name}</dt>
              <dd className="text-muted-foreground">{s.holds}</dd>
            </div>
          ))}
        </dl>
      </div>
    </section>
  )
}
