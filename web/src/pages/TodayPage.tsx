import { CircleCheck, Download, Sparkles } from 'lucide-react'
import { useState } from 'react'
import { useSearchParams } from 'react-router'
import { toast } from 'sonner'
import { QueryState } from '@/components/QueryState'
import { TaskCard } from '@/components/today/TaskCard'
import { TaskTable } from '@/components/today/TaskTable'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { useCopilot } from '@/copilot/context'
import { api, useMeta, useToday } from '@/lib/api'
import { loadDone, toggleDone } from '@/lib/checklist'
import { money, monthDay, weekdayDate } from '@/lib/format'

const ISO = /^\d{4}-\d{2}-\d{2}$/

function Count({ label, value, sub }: { label: string; value: string | number; sub: string }) {
  return (
    <div className="rounded-xl border bg-card px-4 py-3.5">
      <div className="text-sm text-muted-foreground">{label}</div>
      <div className="tabular mt-1 text-2xl font-semibold tracking-tight">{value}</div>
      <div className="mt-0.5 text-xs text-muted-foreground">{sub}</div>
    </div>
  )
}

async function downloadChecklist(date: string) {
  try {
    const md = await api.getText(`/api/today/markdown?date=${date}`)
    const url = URL.createObjectURL(new Blob([md], { type: 'text/markdown' }))
    const a = Object.assign(document.createElement('a'), { href: url, download: `csm-day-${date}.md` })
    a.click()
    URL.revokeObjectURL(url)
  } catch {
    toast.error("Couldn't download the checklist. Try again.")
  }
}

export function TodayPage() {
  const { data: meta } = useMeta()
  const copilot = useCopilot()
  const [params, setParams] = useSearchParams()
  const asked = params.get('date')
  // No date in the URL means the data's as-of date, which the server picks.
  const query = useToday(asked && ISO.test(asked) ? asked : undefined)
  // Ticks made on this page for one date; any other date reads what was saved for it.
  const [ticked, setTicked] = useState<{ date: string; done: Set<string> } | null>(null)
  const planDate = query.data?.date
  const done = !planDate ? new Set<string>() : ticked?.date === planDate ? ticked.done : loadDone(planDate)

  const pickDate = (v: string) =>
    setParams((p) => {
      const next = new URLSearchParams(p)
      if (v && v !== meta?.as_of) next.set('date', v)
      else next.delete('date')
      return next
    }, { replace: true })

  return (
    <QueryState query={query}>
      {(plan) => {
        const today = plan.tasks.filter((t) => t.when === 'Today')
        const doneToday = today.filter((t) => done.has(t.id)).length
        return (
          <div className="space-y-6">
            <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
              <div className="min-w-0">
                <h1 className="text-2xl font-semibold tracking-tight">Your day: {weekdayDate(plan.date)}</h1>
                <p className="mt-1 max-w-3xl text-sm text-muted-foreground">{plan.headline}</p>
              </div>
              <div className="flex shrink-0 flex-wrap items-center gap-2">
                <label className="flex items-center gap-2 text-sm text-muted-foreground">
                  Plan for
                  <Input
                    type="date"
                    value={plan.date}
                    onChange={(e) => pickDate(e.target.value)}
                    className="h-8 w-40"
                    title="Defaults to the data's as-of date. Due dates and windows move with the day; health scores don't."
                  />
                </label>
                <Button
                  className="gap-1.5"
                  onClick={() => copilot.ask(`What should I do today (${monthDay(plan.date)})? Give me my plan for the day.`)}
                >
                  <Sparkles /> Brief me with Copilot
                </Button>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
              <Count label="Today" value={plan.counts.Today} sub="must do" />
              <Count label="This week" value={plan.counts['This week']} sub="within 7 days" />
              <Count label="Coming up" value={plan.counts['Coming up']} sub="within 21 days" />
              <Count label="ARR behind today's list" value={money(plan.arr_touched_today)} sub="accounts touched today" />
            </div>

            <section>
              <div className="mb-3 flex items-baseline justify-between gap-3">
                <h2 className="text-lg font-semibold">Must do today</h2>
                {today.length > 0 && (
                  <span className="tabular text-sm text-muted-foreground" aria-live="polite">
                    {doneToday} of {today.length} done
                  </span>
                )}
              </div>
              {today.length === 0 ? (
                <p className="flex items-center gap-2 rounded-xl border bg-card px-4 py-3.5 text-sm">
                  <CircleCheck className="size-4 text-tier-green" aria-hidden />
                  Nothing urgent today. Use the time for the This week list.
                </p>
              ) : (
                <ul className="space-y-2">
                  {today.map((t) => (
                    <TaskCard key={t.id} task={t} done={done.has(t.id)} onToggle={() => setTicked({ date: plan.date, done: toggleDone(plan.date, t.id) })} />
                  ))}
                </ul>
              )}
            </section>

            <TaskTable title="This week" description="Due within 7 days." tasks={plan.tasks.filter((t) => t.when === 'This week')} />
            <TaskTable title="Coming up" description="Due within 21 days." tasks={plan.tasks.filter((t) => t.when === 'Coming up')} />

            <div className="flex flex-col gap-3 border-t pt-5 sm:flex-row sm:items-start sm:justify-between">
              <p className="max-w-3xl text-xs leading-relaxed text-muted-foreground">{plan.method}</p>
              <Button variant="outline" size="sm" className="shrink-0 gap-1.5" onClick={() => downloadChecklist(plan.date)}>
                <Download /> Download checklist
              </Button>
            </div>
          </div>
        )
      }}
    </QueryState>
  )
}
