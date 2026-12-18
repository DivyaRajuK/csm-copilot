import { Building2, CalendarCheck2, ChartColumnBig, Sparkles, TrendingUp, type LucideIcon } from 'lucide-react'

export interface NavItem {
  to: string
  label: string
  icon: LucideIcon
}

export const NAV: NavItem[] = [
  { to: '/app/today', label: 'Today', icon: CalendarCheck2 },
  { to: '/app/portfolio', label: 'Portfolio', icon: ChartColumnBig },
  { to: '/app/accounts', label: 'Accounts', icon: Building2 },
  { to: '/app/growth', label: 'Growth', icon: TrendingUp },
  { to: '/app/copilot', label: 'Copilot', icon: Sparkles },
]
