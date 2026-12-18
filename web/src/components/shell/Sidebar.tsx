import { PanelLeftClose, PanelLeftOpen } from 'lucide-react'
import { Link, NavLink } from 'react-router'
import { cn } from '@/lib/utils'
import { Logo } from './Logo'
import { NAV } from './nav'

export function SidebarNav({ collapsed = false, onNavigate }: { collapsed?: boolean; onNavigate?: () => void }) {
  return (
    <nav className="flex flex-col gap-0.5" aria-label="Main">
      {NAV.map(({ to, label, icon: Icon }) => (
        <NavLink
          key={to}
          to={to}
          onClick={onNavigate}
          title={collapsed ? label : undefined}
          className={({ isActive }) =>
            cn(
              'flex h-9 items-center gap-2.5 rounded-md px-2.5 text-sm text-muted-foreground transition-colors hover:bg-sidebar-accent hover:text-foreground',
              isActive && 'bg-sidebar-accent font-medium text-foreground',
              collapsed && 'justify-center px-0',
            )
          }
        >
          <Icon className="size-4 shrink-0" />
          {!collapsed && label}
        </NavLink>
      ))}
    </nav>
  )
}

export function Sidebar({ collapsed, onToggle }: { collapsed: boolean; onToggle: () => void }) {
  return (
    <aside
      className={cn(
        'sticky top-0 hidden h-svh shrink-0 flex-col border-r bg-sidebar px-3 py-4 md:flex',
        collapsed ? 'w-16' : 'w-60',
      )}
    >
      <Link to="/" className={cn('mb-6 flex h-8 items-center px-1.5', collapsed && 'justify-center px-0')} title="CSM Copilot home">
        <Logo compact={collapsed} />
      </Link>
      <SidebarNav collapsed={collapsed} />
      <div className="mt-auto flex flex-col gap-3">
        {!collapsed && (
          <p className="px-2.5 text-xs leading-relaxed text-muted-foreground">
            Orbitly is a fictional vendor. Every company, person and number here is synthetic.
          </p>
        )}
        <button
          type="button"
          onClick={onToggle}
          className={cn(
            'flex h-8 items-center gap-2 rounded-md px-2.5 text-xs text-muted-foreground hover:bg-sidebar-accent hover:text-foreground',
            collapsed && 'justify-center px-0',
          )}
          aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        >
          {collapsed ? <PanelLeftOpen className="size-4" /> : <PanelLeftClose className="size-4" />}
          {!collapsed && 'Collapse'}
        </button>
      </div>
    </aside>
  )
}
