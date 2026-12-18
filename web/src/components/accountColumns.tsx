import { Link } from 'react-router'
import { HealthBar } from '@/components/HealthBar'
import type { Column } from '@/components/SortableTable'
import { RiskBadge, TierBadge } from '@/components/TierBadge'
import { money, shortDate } from '@/lib/format'
import type { AccountScore } from '@/lib/types'

type Row = AccountScore

/** Columns shared by every account table. Pick the ones a table needs by key. */
export const ACCOUNT_COLUMNS: Record<string, Column<Row>> = {
  name: {
    key: 'name',
    header: 'Account',
    sortBy: 'name',
    className: 'min-w-48',
    cell: (r) => (
      <span className="flex items-center gap-2">
        <Link to={`/app/accounts/${r.slug}`} className="font-medium hover:underline" onClick={(e) => e.stopPropagation()}>
          {r.name}
        </Link>
        {r.at_risk && <RiskBadge />}
      </span>
    ),
  },
  stage: { key: 'stage', header: 'Stage', sortBy: 'stage', cell: (r) => r.stage },
  segment: { key: 'segment', header: 'Segment', sortBy: 'segment', cell: (r) => r.segment },
  arr: { key: 'arr', header: 'ARR', sortBy: 'arr', align: 'right', cell: (r) => money(r.arr) },
  health: {
    key: 'health',
    header: 'Health',
    sortBy: 'score',
    cell: (r) => <HealthBar score={r.score} tier={r.tier} launch={r.model === 'Launch health'} />,
  },
  tier: { key: 'tier', header: 'Tier', sortBy: 'tier', cell: (r) => <TierBadge tier={r.tier} /> },
  renewal: { key: 'renewal', header: 'Renewal', sortBy: 'renewal', className: 'whitespace-nowrap', cell: (r) => shortDate(r.renewal) },
  days: { key: 'days', header: 'Days to renewal', sortBy: 'days_to_renewal', align: 'right', cell: (r) => r.days_to_renewal },
  concern: {
    key: 'concern',
    header: 'Top concern',
    className: 'min-w-56 whitespace-normal text-muted-foreground',
    cell: (r) => r.negative_drivers[0] ?? '',
  },
}

export const pick = (...keys: string[]) => keys.map((k) => ACCOUNT_COLUMNS[k])
