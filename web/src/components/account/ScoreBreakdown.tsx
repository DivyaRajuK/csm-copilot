import { CircleAlert, CircleCheck, TrendingUp } from 'lucide-react'
import { Panel } from '@/components/PageHeader'
import type { AccountDetail } from '@/lib/types'

const titleCase = (s: string) => s.charAt(0).toUpperCase() + s.slice(1)

export function WorkingAndWatch({ d }: { d: AccountDetail }) {
  const s = d.score
  return (
    <>
      <Panel title="What's working">
        <ul className="space-y-2 text-sm">
          {s.positive_drivers.map((x) => (
            <li key={x} className="flex gap-2"><CircleCheck className="mt-0.5 size-4 shrink-0 text-tier-green" aria-hidden />{x}</li>
          ))}
          {s.expansion_signals.map((x) => (
            <li key={x} className="flex gap-2"><TrendingUp className="mt-0.5 size-4 shrink-0 text-primary" aria-hidden />Expansion: {x}</li>
          ))}
          {s.positive_drivers.length + s.expansion_signals.length === 0 && <li className="text-muted-foreground">Nothing stands out yet.</li>}
        </ul>
      </Panel>
      <Panel title="What to watch">
        <ul className="space-y-2 text-sm">
          {s.negative_drivers.map((x) => (
            <li key={x} className="flex gap-2"><CircleAlert className="mt-0.5 size-4 shrink-0 text-tier-yellow" aria-hidden />{x}</li>
          ))}
          {s.negative_drivers.length === 0 && <li className="text-muted-foreground">No concerns in the data.</li>}
        </ul>
      </Panel>
    </>
  )
}

/** Each component of the score: points out of its max, with a bar for the share of the max. */
export function ScoreBreakdown({ d }: { d: AccountDetail }) {
  const launch = d.score.model === 'Launch health'
  return (
    <Panel title={launch ? 'Launch health breakdown' : 'Health score breakdown'} description={`${d.score.score} of 100 points.`}>
      <table className="w-full text-sm">
        <thead className="sr-only">
          <tr><th>Component</th><th>Points</th><th>Share of max</th></tr>
        </thead>
        <tbody>
          {d.components.map((c) => (
            <tr key={c.component} className="border-b last:border-0">
              <td className="py-2 pr-4">{titleCase(c.component)}</td>
              <td className="tabular w-20 py-2 pr-4 text-right">
                {c.points}<span className="text-muted-foreground"> / {c.max}</span>
              </td>
              <td className="w-2/5 py-2">
                <span className="block h-1.5 overflow-hidden rounded-full bg-muted" aria-hidden>
                  <span className="block h-full rounded-full bg-chart-1" style={{ width: `${(c.points / c.max) * 100}%` }} />
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </Panel>
  )
}
