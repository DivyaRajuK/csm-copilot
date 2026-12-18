import {
  CalendarDays, Flag, HeartHandshake, LifeBuoy, MessageSquareWarning, RefreshCw, Reply, Rocket, TrendingUp, type LucideIcon,
} from 'lucide-react'

export const CATEGORY_ICON: Record<string, LucideIcon> = {
  Meeting: CalendarDays,
  'Follow-up': Reply,
  Support: LifeBuoy,
  Launch: Rocket,
  Renewal: RefreshCw,
  Relationship: HeartHandshake,
  Feedback: MessageSquareWarning,
  Growth: TrendingUp,
  'Success plan': Flag,
}
