import { ArrowUp, RotateCcw } from 'lucide-react'
import { useEffect, useRef } from 'react'
import { Button } from '@/components/ui/button'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Textarea } from '@/components/ui/textarea'
import { cn } from '@/lib/utils'
import { KeyForm } from './KeyForm'
import { Message } from './Message'
import { SUGGESTED } from './suggested'
import { type Depth, useCopilot } from './context'

function Controls() {
  const c = useCopilot()
  const items = c.engines.map((e) => ({ value: e.id, label: e.label }))
  return (
    <div className="flex flex-wrap items-center gap-2">
      {c.engine && (
        <Select items={items} value={c.engine.id} onValueChange={(v) => v && c.setEngine(v as typeof c.engine.id)}>
          <SelectTrigger className="h-7 min-w-28 text-xs" aria-label="Engine">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {items.map((i) => (
              <SelectItem key={i.value} value={i.value}>{i.label}</SelectItem>
            ))}
          </SelectContent>
        </Select>
      )}
      <div className="inline-flex rounded-md border p-0.5" role="group" aria-label="Depth">
        {(['fast', 'thorough'] as Depth[]).map((d) => (
          <button
            key={d}
            type="button"
            aria-pressed={c.depth === d}
            onClick={() => c.setDepth(d)}
            title={d === 'fast' ? 'Quicker, cheaper model' : 'Slower, more careful model'}
            className={cn('h-6 rounded px-2 text-xs capitalize', c.depth === d ? 'bg-muted font-medium text-foreground' : 'text-muted-foreground hover:text-foreground')}
          >
            {d}
          </button>
        ))}
      </div>
      {c.messages.length > 0 && (
        <Button variant="ghost" size="xs" onClick={c.newConversation} className="gap-1 text-muted-foreground">
          <RotateCcw /> New conversation
        </Button>
      )}
    </div>
  )
}

function Suggestions({ compact }: { compact: boolean }) {
  const c = useCopilot()
  return (
    <div className="space-y-3">
      <div>
        <h2 className={cn('font-semibold tracking-tight', compact ? 'text-base' : 'text-xl')}>What do you need for your book today?</h2>
        <p className="mt-1 text-sm text-muted-foreground">
          Copilot pulls usage, support, NPS, stakeholder and CRM data, reasons over it, and drafts client-ready output. Every claim is cited
          back to the data.
        </p>
      </div>
      <ul className="flex flex-wrap gap-2">
        {SUGGESTED.map((q) => (
          <li key={q}>
            <button
              type="button"
              onClick={() => c.send(q)}
              className="rounded-full border bg-card px-3 py-1.5 text-left text-sm hover:border-primary/40 hover:bg-primary/5"
            >
              {q}
            </button>
          </li>
        ))}
      </ul>
    </div>
  )
}

function Composer() {
  const c = useCopilot()
  const ref = useRef<HTMLTextAreaElement>(null)
  // A prefilled ask focuses the box, unless Copilot is asking for a key first: then the key field has focus,
  // so a pasted key can never land in the message.
  const { draft, keyPrompt } = c
  useEffect(() => {
    if (draft && !keyPrompt) ref.current?.focus()
  }, [draft, keyPrompt])
  const submit = () => c.send(c.draft)
  return (
    <form
      className="relative"
      onSubmit={(e) => {
        e.preventDefault()
        submit()
      }}
    >
      <label htmlFor="copilot-input" className="sr-only">Ask Copilot</label>
      <Textarea
        id="copilot-input"
        ref={ref}
        value={c.draft}
        onChange={(e) => c.setDraft(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
            e.preventDefault()
            submit()
          }
        }}
        maxLength={4000}
        rows={2}
        placeholder="Ask about an account or your portfolio"
        className="min-h-16 resize-none pr-12"
      />
      <Button
        type="submit"
        size="icon-sm"
        className="absolute right-2 bottom-2"
        disabled={!c.draft.trim() || c.streaming}
        aria-label="Send"
      >
        <ArrowUp />
      </Button>
    </form>
  )
}

/** The conversation, used by both the side panel and the full Copilot page. */
export function ChatView({ variant }: { variant: 'panel' | 'page' }) {
  const c = useCopilot()
  const end = useRef<HTMLDivElement>(null)
  const last = c.messages[c.messages.length - 1]
  useEffect(() => {
    end.current?.scrollIntoView({ block: 'end', behavior: 'smooth' })
  }, [c.messages.length, last?.status, last?.tools.length])

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className={cn('border-b py-2.5', variant === 'panel' ? 'px-4' : 'px-0')}>
        <Controls />
      </div>
      <div className={cn('min-h-0 flex-1 overflow-y-auto py-5', variant === 'panel' ? 'px-4' : 'px-0')} aria-live="polite">
        {c.messages.length === 0 ? (
          <Suggestions compact={variant === 'panel'} />
        ) : (
          <div className="space-y-5">
            {c.messages.map((m, i) => (
              <Message key={m.id} m={m} question={m.role === 'assistant' ? c.messages[i - 1]?.text : undefined} />
            ))}
          </div>
        )}
        <div ref={end} />
      </div>
      <div className={cn('space-y-2 border-t pt-3 pb-4', variant === 'panel' ? 'px-4' : 'px-0')}>
        <KeyForm />
        <Composer />
      </div>
    </div>
  )
}
