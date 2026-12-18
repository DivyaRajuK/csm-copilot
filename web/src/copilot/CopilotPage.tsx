import { useEffect, useRef } from 'react'
import { useSearchParams } from 'react-router'
import { ChatView } from './ChatView'
import { useCopilot } from './context'

/** Full-page Copilot. `?q=` (from links elsewhere) is sent once on arrival. */
export function CopilotPage() {
  const c = useCopilot()
  const [params, setParams] = useSearchParams()
  const sent = useRef(false)
  const q = params.get('q')

  useEffect(() => {
    if (!q || sent.current || !c.engine) return
    sent.current = true
    c.send(q)
    setParams({}, { replace: true })
  }, [q, c, setParams])

  return (
    <div className="mx-auto flex h-[calc(100svh-3.5rem-4rem)] max-w-3xl flex-col">
      <h1 className="sr-only">Copilot</h1>
      <ChatView variant="page" />
    </div>
  )
}
