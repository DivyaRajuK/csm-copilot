import { useNavigate } from 'react-router'
import { Bar, BarChart, Cell, LabelList, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { money } from '@/lib/format'
import type { AccountScore, Tier } from '@/lib/types'

const TIER_FILL: Record<Tier, string> = { Green: 'var(--tier-green)', Yellow: 'var(--tier-yellow)', Red: 'var(--tier-red)' }
const ROW = 30

function TierLegend() {
  const items: [Tier, string][] = [['Green', 'Green, 75 and up'], ['Yellow', 'Yellow, 55 to 74'], ['Red', 'Red, under 55']]
  return (
    <ul className="mb-3 flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground" aria-label="Health tier">
      {items.map(([t, label]) => (
        <li key={t} className="flex items-center gap-1.5">
          <span className="size-2.5 rounded-sm" style={{ background: TIER_FILL[t] }} aria-hidden />
          {label}
        </li>
      ))}
    </ul>
  )
}

function ChartTooltip({ active, payload }: { active?: boolean; payload?: { payload: AccountScore }[] }) {
  if (!active || !payload?.length) return null
  const a = payload[0].payload
  return (
    <div className="rounded-md border bg-popover px-3 py-2 text-xs shadow-sm">
      <div className="mb-1 font-medium text-foreground">{a.name}</div>
      <div className="grid grid-cols-[auto_auto] gap-x-3 gap-y-0.5 text-muted-foreground">
        <span>ARR</span><span className="tabular text-right text-foreground">{money(a.arr)}</span>
        <span>Health</span><span className="tabular text-right text-foreground">{a.score}, {a.tier}</span>
        <span>Renews in</span><span className="tabular text-right text-foreground">{a.days_to_renewal} days</span>
      </div>
    </div>
  )
}

/** Where the ARR sits: one bar per account, largest first, colored by health tier. */
export function ArrByAccountChart({ accounts }: { accounts: AccountScore[] }) {
  const navigate = useNavigate()
  const data = [...accounts].sort((a, b) => b.arr - a.arr)
  return (
    <div>
      <TierLegend />
      <div style={{ height: data.length * ROW + 8 }}>
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} layout="vertical" margin={{ top: 0, right: 56, bottom: 0, left: 0 }} barCategoryGap={8}>
            <XAxis type="number" hide domain={[0, 'dataMax']} />
            <YAxis
              type="category"
              dataKey="name"
              width={210}
              tickLine={false}
              axisLine={false}
              tick={{ fill: 'var(--muted-foreground)', fontSize: 12 }}
            />
            <Tooltip content={<ChartTooltip />} cursor={{ fill: 'var(--muted)', opacity: 0.6 }} />
            <Bar
              dataKey="arr"
              radius={[0, 4, 4, 0]}
              maxBarSize={16}
              isAnimationActive={false}
              className="cursor-pointer"
              onClick={(d) => navigate(`/app/accounts/${(d as unknown as { payload: AccountScore }).payload.slug}`)}
            >
              {data.map((a) => (
                <Cell key={a.slug} fill={TIER_FILL[a.tier]} />
              ))}
              <LabelList
                dataKey="arr"
                position="right"
                formatter={(v) => money(Number(v))}
                style={{ fill: 'var(--foreground)', fontSize: 12, fontVariantNumeric: 'tabular-nums' }}
              />
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}
