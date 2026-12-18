import { Bar, BarChart, CartesianGrid, LabelList, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Panel } from '@/components/PageHeader'
import { niceTicks } from '@/lib/chart'
import { monthLabel, pct } from '@/lib/format'
import type { AccountDetail, UsageMonth } from '@/lib/types'

const AXIS = { fill: 'var(--muted-foreground)', fontSize: 12 }

function UsageTooltip({ active, payload }: { active?: boolean; payload?: { payload: UsageMonth }[] }) {
  if (!active || !payload?.length) return null
  const u = payload[0].payload
  return (
    <div className="rounded-md border bg-popover px-3 py-2 text-xs shadow-sm">
      <div className="mb-1 font-medium">{monthLabel(u.month, true)}</div>
      <div className="grid grid-cols-[auto_auto] gap-x-3 text-muted-foreground">
        <span>Active users</span><span className="tabular text-right text-foreground">{u.monthly_active_users}</span>
        <span>Seats</span><span className="tabular text-right text-foreground">{u.seats_purchased}</span>
      </div>
    </div>
  )
}

/** Monthly active users over 12 months, against the seats purchased (dashed). One series, so no legend. */
export function UsageChart({ usage }: { usage: UsageMonth[] }) {
  const seats = usage[usage.length - 1]?.seats_purchased ?? 0
  const ticks = niceTicks(Math.max(seats, ...usage.map((u) => u.monthly_active_users)))
  return (
    <div className="h-64">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={usage} margin={{ top: 20, right: 12, bottom: 0, left: -12 }}>
          <CartesianGrid vertical={false} stroke="var(--border)" />
          <XAxis dataKey="month" tickFormatter={(m) => monthLabel(m)} tick={AXIS} tickLine={false} axisLine={{ stroke: 'var(--border)' }} interval="preserveStartEnd" minTickGap={16} />
          <YAxis domain={[0, ticks[ticks.length - 1]]} ticks={ticks} tick={AXIS} tickLine={false} axisLine={false} width={48} allowDecimals={false} />
          <ReferenceLine
            y={seats}
            stroke="var(--muted-foreground)"
            strokeDasharray="4 4"
            label={{ value: `Seats purchased (${seats})`, position: 'insideTopRight', fill: 'var(--muted-foreground)', fontSize: 12, dy: -16 }}
          />
          <Tooltip content={<UsageTooltip />} cursor={{ stroke: 'var(--muted-foreground)', strokeOpacity: 0.4 }} />
          <Line
            type="monotone"
            dataKey="monthly_active_users"
            name="Active users"
            stroke="var(--chart-1)"
            strokeWidth={2}
            dot={{ r: 3, fill: 'var(--chart-1)', stroke: 'var(--card)', strokeWidth: 2 }}
            activeDot={{ r: 5, stroke: 'var(--card)', strokeWidth: 2 }}
            isAnimationActive={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}

/** Share of last month's active users in each product area, with the 25% adoption bar dashed. */
export function FeatureAdoptionChart({ rows }: { rows: AccountDetail['feature_adoption'] }) {
  return (
    <div style={{ height: rows.length * 34 + 28 }}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={rows} layout="vertical" margin={{ top: 0, right: 44, bottom: 0, left: 0 }} barCategoryGap={8}>
          <XAxis type="number" domain={[0, 1]} ticks={[0, 0.25, 0.5, 0.75, 1]} tickFormatter={(v) => pct(v)} tick={AXIS} tickLine={false} axisLine={{ stroke: 'var(--border)' }} />
          <YAxis type="category" dataKey="label" width={150} tick={AXIS} tickLine={false} axisLine={false} />
          <ReferenceLine x={0.25} stroke="var(--muted-foreground)" strokeDasharray="4 4" />
          <Tooltip
            cursor={{ fill: 'var(--muted)', opacity: 0.6 }}
            content={({ active, payload }) =>
              active && payload?.length ? (
                <div className="rounded-md border bg-popover px-3 py-2 text-xs shadow-sm">
                  <div className="font-medium">{payload[0].payload.label}</div>
                  <div className="text-muted-foreground">
                    {payload[0].payload.users} users, {pct(payload[0].payload.share)} of active
                  </div>
                </div>
              ) : null
            }
          />
          <Bar dataKey="share" fill="var(--chart-1)" radius={[0, 4, 4, 0]} maxBarSize={16} isAnimationActive={false}>
            <LabelList dataKey="share" position="right" formatter={(v) => pct(Number(v))} style={{ fill: 'var(--foreground)', fontSize: 12 }} />
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}

export function UsagePanels({ d }: { d: AccountDetail }) {
  if (!d.usage_12m.length) return null
  const month = d.feature_adoption[0]?.month
  return (
    <div className="grid gap-4 lg:grid-cols-5">
      <Panel title="Usage over the last 12 months" description="Monthly active users. Dashed line: seats purchased." className="lg:col-span-3">
        <UsageChart usage={d.usage_12m} />
      </Panel>
      <Panel
        title="Feature adoption"
        description={`Share of active users in ${month ? monthLabel(month, true) : 'the last month'}. Dashed line: 25%, the bar for counting an area as adopted.`}
        className="lg:col-span-2"
      >
        <FeatureAdoptionChart rows={d.feature_adoption} />
      </Panel>
    </div>
  )
}
