import { Building2, Sparkles } from 'lucide-react'
import { useEffect } from 'react'
import { useNavigate } from 'react-router'
import { Command, CommandDialog, CommandEmpty, CommandGroup, CommandInput, CommandItem, CommandList } from '@/components/ui/command'
import { useCopilot } from '@/copilot/context'
import { SUGGESTED } from '@/copilot/suggested'
import { useAccounts } from '@/lib/api'
import { NAV } from './nav'

export function CommandPalette({ open, onOpenChange }: { open: boolean; onOpenChange: (o: boolean) => void }) {
  const navigate = useNavigate()
  const { data: accounts = [] } = useAccounts()
  const copilot = useCopilot()

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key.toLowerCase() === 'k' && (e.metaKey || e.ctrlKey)) {
        e.preventDefault()
        onOpenChange(!open)
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [open, onOpenChange])

  const go = (fn: () => void) => {
    onOpenChange(false)
    fn()
  }

  return (
    <CommandDialog open={open} onOpenChange={onOpenChange} title="Search" description="Jump to a page or an account, or ask Copilot">
      <Command>
      <CommandInput placeholder="Search accounts, pages or questions" />
      <CommandList>
        <CommandEmpty>Nothing matches. Try an account name.</CommandEmpty>
        <CommandGroup heading="Pages">
          {NAV.map(({ to, label, icon: Icon }) => (
            <CommandItem key={to} value={`page ${label}`} onSelect={() => go(() => navigate(to))}>
              <Icon /> {label}
            </CommandItem>
          ))}
        </CommandGroup>
        <CommandGroup heading="Accounts">
          {[...accounts].sort((a, b) => a.name.localeCompare(b.name)).map((a) => (
            <CommandItem key={a.slug} value={`account ${a.name} ${a.segment} ${a.stage}`} onSelect={() => go(() => navigate(`/app/accounts/${a.slug}`))}>
              <Building2 /> {a.name}
              <span className="ml-auto text-xs text-muted-foreground">{a.stage}</span>
            </CommandItem>
          ))}
        </CommandGroup>
        <CommandGroup heading="Ask Copilot">
          {SUGGESTED.map((q) => (
            <CommandItem key={q} value={`ask ${q}`} onSelect={() => go(() => copilot.ask(q))}>
              <Sparkles /> <span className="truncate">{q}</span>
            </CommandItem>
          ))}
        </CommandGroup>
      </CommandList>
      </Command>
    </CommandDialog>
  )
}
