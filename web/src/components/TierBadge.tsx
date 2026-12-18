import { cn } from '@/lib/utils'
import type { Tier } from '@/lib/types'

const DOT: Record<Tier, string> = { Green: 'bg-tier-green', Yellow: 'bg-tier-yellow', Red: 'bg-tier-red' }

/** Health tier: always a colored dot plus the word, never color alone. */
export function TierBadge({ tier, className }: { tier: Tier; className?: string }) {
  return (
    <span className={cn('inline-flex items-center gap-1.5 text-sm whitespace-nowrap', className)}>
      <span aria-hidden className={cn('size-2 rounded-full', DOT[tier])} />
      {tier}
    </span>
  )
}

/** "At risk" marker used in tables and headers. */
export function RiskBadge({ className }: { className?: string }) {
  return (
    <span
      className={cn(
        'inline-flex items-center rounded-full bg-tier-red-soft px-2 py-0.5 text-xs font-medium text-[#b42324] dark:text-tier-red whitespace-nowrap',
        className,
      )}
    >
      At risk
    </span>
  )
}
