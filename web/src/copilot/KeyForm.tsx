import { KeyRound } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { lastFour } from '@/lib/keys'
import { useCopilot } from './context'

const HELP_HOST = (url: string) => {
  try {
    return new URL(url.startsWith('http') ? url : `https://${url}`).host
  } catch {
    return url
  }
}

/** The visitor's own API key for the chosen engine: paste, keep for this tab, forget. */
export function KeyForm() {
  const c = useCopilot()
  const [value, setValue] = useState('')
  const input = useRef<HTMLInputElement>(null)
  const engine = c.engine

  useEffect(() => {
    if (c.keyPrompt) input.current?.focus()
  }, [c.keyPrompt])

  if (!engine) return null

  if (c.key) {
    return (
      <div className="flex items-center justify-between gap-2 rounded-lg border bg-muted/40 px-3 py-2 text-xs text-muted-foreground">
        <span className="flex items-center gap-1.5">
          <KeyRound className="size-3.5" aria-hidden />
          <span>
            {engine.label} key <span className="tabular">{lastFour(c.key)}</span>, kept in this tab only
          </span>
        </span>
        <Button variant="ghost" size="xs" onClick={c.forgetKey}>
          Forget key
        </Button>
      </div>
    )
  }

  return (
    <form
      className="space-y-2 rounded-lg border bg-card p-3"
      onSubmit={(e) => {
        e.preventDefault()
        c.saveKey(value)
        setValue('')
      }}
    >
      <label htmlFor="copilot-key" className="block text-sm font-medium">
        {engine.label} API key
      </label>
      <div className="flex gap-2">
        <Input
          id="copilot-key"
          ref={input}
          type="password"
          autoComplete="off"
          spellCheck={false}
          value={value}
          onChange={(e) => setValue(e.target.value)}
          placeholder="Paste your key"
          className="h-8"
          aria-describedby="copilot-key-help"
        />
        <Button type="submit" size="sm" disabled={!value.trim()}>
          Use key
        </Button>
      </div>
      <p id="copilot-key-help" className="text-xs leading-relaxed text-muted-foreground">
        Chat runs on your own API key. It stays in this browser tab and is sent only with your questions. Today, Portfolio, Accounts and
        Growth need none.
        {!c.hosted && ' Running locally, a key set in your environment works too: leave this empty to use it.'}
        {engine.key_help && (
          <>
            {' '}Get one at{' '}
            <a href={engine.key_help.startsWith('http') ? engine.key_help : `https://${engine.key_help}`} target="_blank" rel="noreferrer noopener" className="text-primary underline underline-offset-2">
              {HELP_HOST(engine.key_help)}
            </a>
            .
          </>
        )}
      </p>
    </form>
  )
}
