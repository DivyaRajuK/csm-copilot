import { cn } from '@/lib/utils'
import type { Tier } from '@/lib/types'

const FILL: Record<Tier, string> = { Green: 'bg-tier-green', Yellow: 'bg-tier-yellow', Red: 'bg-tier-red' }

/** Score out of 100 as a number plus a thin bar in the tier color. The number always carries the value. */
export function HealthBar({ score, tier, launch = false, className }: {
  score: number
  tier: Tier
  launch?: boolean
  className?: string
}) {
  return (
    <span className={cn('inline-flex items-center gap-2', className)}>
      <span className="tabular w-7 text-right font-medium">{score}</span>
      <span className="h-1.5 w-16 overflow-hidden rounded-full bg-muted" aria-hidden>
        <span className={cn('block h-full rounded-full', FILL[tier])} style={{ width: `${Math.max(0, Math.min(100, score))}%` }} />
      </span>
      {launch && (
        <span className="rounded-full border px-1.5 text-[0.7rem] leading-4 text-muted-foreground" title="Launch Health: this account isn't live yet">
          Launch
        </span>
      )}
    </span>
  )
}
