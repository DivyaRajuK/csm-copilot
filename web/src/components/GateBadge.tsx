import { cn } from '@/lib/utils'
import type { Gate } from '@/lib/types'

const STYLE: Record<Gate, string> = {
  Ready: 'bg-tier-green-soft text-foreground',
  Nurture: 'bg-tier-yellow-soft text-foreground',
  'Not now': 'bg-muted text-muted-foreground',
  'No signal': 'bg-muted text-muted-foreground',
  'Not live': 'bg-muted text-muted-foreground',
}

/** Expansion gate: the word always carries the meaning; color only reinforces it. */
export function GateBadge({ gate, className }: { gate: Gate; className?: string }) {
  return (
    <span className={cn('inline-flex rounded-full px-2 py-0.5 text-xs font-medium whitespace-nowrap', STYLE[gate], className)}>
      {gate}
    </span>
  )
}
