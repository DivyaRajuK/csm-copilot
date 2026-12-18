const STEPS = [
  {
    title: 'The data',
    body: 'A synthetic book of 14 accounts for a fictional vendor: usage, tickets, NPS, stakeholders, CRM, call notes, launch plans and sales handoffs.',
  },
  {
    title: 'Rules score it',
    body: 'Account health, launch health, expansion and advocacy readiness are computed in Python. Same data, same score, every time, and each point is explained.',
  },
  {
    title: 'An agent reasons over it',
    body: 'Claude, Gemini or OpenAI calls 18 read-only tools, treats the score as a starting point rather than a verdict, and cites the record behind every claim.',
  },
]

export function HowItWorks() {
  return (
    <section id="how-it-works" className="mx-auto max-w-6xl scroll-mt-14 px-5 py-16 sm:px-8 lg:py-24">
      <h2 className="max-w-2xl text-3xl leading-tight font-semibold tracking-[-0.02em] text-balance sm:text-[2.25rem]">
        Code does the arithmetic. The model does the judgment.
      </h2>
      <p className="mt-4 max-w-2xl text-lg leading-relaxed text-muted-foreground">
        Scores never come from the model, so they never drift. The model's job is the part a spreadsheet can't do: deciding what the
        numbers mean for this customer this week, and writing it up.
      </p>
      <ol className="mt-12 grid gap-px overflow-hidden rounded-2xl border bg-border md:grid-cols-3">
        {STEPS.map((s, i) => (
          <li key={s.title} className="bg-card p-6">
            <span className="tabular flex size-7 items-center justify-center rounded-full bg-primary/10 text-sm font-semibold text-primary">
              {i + 1}
            </span>
            <h3 className="mt-4 text-lg font-semibold tracking-tight">{s.title}</h3>
            <p className="mt-2 leading-relaxed text-muted-foreground">{s.body}</p>
          </li>
        ))}
      </ol>
    </section>
  )
}
