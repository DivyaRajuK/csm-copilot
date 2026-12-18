import { Menu, Moon, Search, Sparkles, Sun } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { useCopilot } from '@/copilot/context'
import { useMeta } from '@/lib/api'
import { shortDate } from '@/lib/format'
import { useTheme } from '@/lib/theme'

export function TopBar({ onSearch, onMenu }: { onSearch: () => void; onMenu: () => void }) {
  const { data: meta } = useMeta()
  const { theme, setTheme } = useTheme()
  const copilot = useCopilot()
  const isMac = typeof navigator !== 'undefined' && /Mac|iPhone|iPad/.test(navigator.platform)

  return (
    <header className="sticky top-0 z-30 flex h-14 items-center gap-2 border-b bg-background/85 px-4 backdrop-blur md:px-6">
      <Button variant="ghost" size="icon" className="md:hidden" onClick={onMenu} aria-label="Open menu">
        <Menu />
      </Button>
      {meta && (
        <span className="hidden text-xs text-muted-foreground sm:inline" title={meta.disclaimer}>
          Synthetic book of business, data as of {shortDate(meta.as_of)}
        </span>
      )}
      <div className="ml-auto flex items-center gap-1.5">
        <button
          type="button"
          onClick={onSearch}
          className="flex h-8 items-center gap-2 rounded-md border bg-card px-2.5 text-sm text-muted-foreground hover:text-foreground sm:w-56"
        >
          <Search className="size-4" />
          <span className="hidden sm:inline">Search</span>
          <kbd className="ml-auto hidden rounded border bg-muted px-1.5 text-[0.7rem] sm:inline">{isMac ? '⌘K' : 'Ctrl K'}</kbd>
        </button>
        <Button size="sm" onClick={() => copilot.open()} className="gap-1.5">
          <Sparkles /> <span className="hidden sm:inline">Ask Copilot</span>
        </Button>
        <Button
          variant="ghost"
          size="icon"
          onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}
          aria-label={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
        >
          {theme === 'dark' ? <Sun /> : <Moon />}
        </Button>
      </div>
    </header>
  )
}
