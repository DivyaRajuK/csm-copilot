import { Maximize2 } from 'lucide-react'
import { Link } from 'react-router'
import { Sheet, SheetContent, SheetDescription, SheetTitle } from '@/components/ui/sheet'
import { ChatView } from './ChatView'
import { useCopilot } from './context'

/** Copilot beside any app page. Same conversation as the full Copilot page. */
export function CopilotPanel() {
  const c = useCopilot()
  return (
    <Sheet open={c.isOpen} onOpenChange={(o) => (o ? c.open() : c.close())}>
      <SheetContent side="right" className="w-full! gap-0 p-0 sm:max-w-xl!" showCloseButton>
        <div className="flex items-center justify-between gap-2 border-b px-4 py-3 pr-12">
          <div>
            <SheetTitle className="text-base">Copilot</SheetTitle>
            <SheetDescription className="text-xs">Answers cite the data they come from.</SheetDescription>
          </div>
          <Link to="/app/copilot" onClick={c.close} className="flex items-center gap-1 text-xs text-muted-foreground hover:text-foreground">
            <Maximize2 className="size-3.5" aria-hidden /> Full page
          </Link>
        </div>
        <ChatView variant="panel" />
      </SheetContent>
    </Sheet>
  )
}
