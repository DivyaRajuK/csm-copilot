import { lazy, type ReactNode, Suspense, useCallback, useMemo, useRef, useState } from 'react'
import { useLocation } from 'react-router'
import { useMeta } from '@/lib/api'
import * as keys from '@/lib/keys'
import { readEvents } from '@/lib/sse'
import type { Engine } from '@/lib/types'
import { type ChatMessage, CopilotContext, type CopilotApi, type Depth } from './context'

const ENGINE_KEY = 'csm-copilot:engine'
// The panel (with the Markdown renderer) loads the first time Copilot opens, not with every page.
const CopilotPanel = lazy(() => import('./CopilotPanel').then((m) => ({ default: m.CopilotPanel })))
const uid = () => Math.random().toString(36).slice(2)

/** One conversation shared by the side panel and the Copilot page. Nothing here is kept after the tab closes. */
export function CopilotProvider({ children }: { children: ReactNode }) {
  const { data: meta } = useMeta()
  const location = useLocation()
  const onPage = location.pathname === '/app/copilot'
  const inApp = location.pathname.startsWith('/app')

  const engines = useMemo(() => meta?.engines ?? [], [meta])
  const [engineId, setEngineId] = useState<Engine['id'] | null>(() => localStorage.getItem(ENGINE_KEY) as Engine['id'] | null)
  const engine = engines.find((e) => e.id === engineId) ?? engines[0]
  const [depth, setDepthState] = useState<Depth>('fast')
  // Keys this page has saved or forgotten; anything else is read from sessionStorage.
  const [keyEdits, setKeyEdits] = useState<Record<string, string | null>>({})
  const key = engine ? (engine.id in keyEdits ? keyEdits[engine.id] : keys.getKey(engine.id)) : null
  const [isOpen, setOpen] = useState(false)
  // Leaving the app (for the landing page) closes the panel.
  if (isOpen && !inApp) setOpen(false)
  const [panelWanted, setPanelWanted] = useState(false)
  if (isOpen && !panelWanted) setPanelWanted(true)
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [streaming, setStreaming] = useState(false)
  const [draft, setDraft] = useState('')
  const [keyPrompt, setKeyPrompt] = useState(false)
  const conversationId = useRef<string | null>(null)
  const abort = useRef<AbortController | null>(null)

  const hosted = meta?.hosted ?? true
  const needsKey = hosted && !key

  const reset = useCallback(() => {
    abort.current?.abort()
    conversationId.current = null
    setMessages([])
    setStreaming(false)
  }, [])

  const patch = (id: string, f: (m: ChatMessage) => ChatMessage) => setMessages((ms) => ms.map((m) => (m.id === id ? f(m) : m)))

  const send = useCallback(
    async (text: string, opts?: { accountSlug?: string }) => {
      const message = text.trim()
      if (!message || !engine) return
      // One answer at a time: a new ask while one is running waits in the box.
      if (streaming || needsKey) {
        setDraft(message)
        if (needsKey) setKeyPrompt(true)
        return
      }
      setDraft('')
      setKeyPrompt(false)
      const followUp = conversationId.current !== null
      const user: ChatMessage = { id: uid(), role: 'user', text: message, status: 'done', tools: [] }
      const reply: ChatMessage = {
        id: uid(), role: 'assistant', text: '', status: 'streaming', tools: [], accountSlug: opts?.accountSlug, engineLabel: engine.label,
      }
      setMessages((ms) => [...ms, user, reply])
      setStreaming(true)
      const ctrl = new AbortController()
      abort.current = ctrl
      try {
        const res = await fetch('/api/chat', {
          method: 'POST',
          signal: ctrl.signal,
          headers: { 'Content-Type': 'application/json', ...(key ? { 'X-Provider-Key': key } : {}) },
          body: JSON.stringify({ message, provider: engine.id, depth, conversation_id: conversationId.current }),
        })
        if (!res.ok) {
          const body = await res.json().catch(() => null)
          const detail = typeof body?.detail === 'string' ? body.detail : JSON.stringify(body?.detail ?? res.statusText)
          patch(reply.id, (m) => ({ ...m, status: 'error', error: { hint: "Copilot couldn't take that message. Check it and try again.", detail } }))
          return
        }
        for await (const e of readEvents(res)) {
          if (e.type === 'tool_call') patch(reply.id, (m) => ({ ...m, tools: [...m.tools, { name: e.name, args: e.args }] }))
          else if (e.type === 'answer')
            patch(reply.id, (m) => ({ ...m, text: e.text, status: 'done', usage: { model: e.model, input_tokens: e.input_tokens, output_tokens: e.output_tokens } }))
          else if (e.type === 'error') patch(reply.id, (m) => ({ ...m, status: 'error', error: { hint: e.hint, detail: e.detail } }))
          else if (e.type === 'done') {
            conversationId.current = e.conversation_id
            if (e.new_conversation && followUp) patch(reply.id, (m) => ({ ...m, restarted: true }))
          }
        }
        // A stream that ended without an answer or an error was cut off.
        patch(reply.id, (m) =>
          m.status === 'streaming'
            ? { ...m, status: 'error', error: { hint: 'The connection closed before Copilot finished. Try again.', detail: '' } }
            : m,
        )
      } catch (err) {
        if (ctrl.signal.aborted) return
        patch(reply.id, (m) => ({
          ...m, status: 'error', error: { hint: "Couldn't reach Copilot. Check your connection and try again.", detail: String(err) },
        }))
      } finally {
        if (abort.current === ctrl) {
          abort.current = null
          setStreaming(false)
        }
      }
    },
    [engine, streaming, needsKey, key, depth],
  )

  const api = useMemo<CopilotApi>(
    () => ({
      isOpen,
      open: () => {
        if (!onPage) setOpen(true)
      },
      close: () => setOpen(false),
      ask: (text, opts) => {
        if (!onPage) setOpen(true)
        void send(text, opts)
      },
      engines,
      engine,
      setEngine: (id) => {
        if (id === engine?.id) return
        localStorage.setItem(ENGINE_KEY, id)
        setEngineId(id)
        reset()
      },
      depth,
      setDepth: (d) => {
        if (d === depth) return
        setDepthState(d)
        reset()
      },
      hosted,
      key,
      saveKey: (value) => {
        if (!engine || !value.trim()) return
        keys.setKey(engine.id, value)
        setKeyEdits((m) => ({ ...m, [engine.id]: value.trim() }))
        setKeyPrompt(false)
      },
      forgetKey: () => {
        if (!engine) return
        keys.forgetKey(engine.id)
        setKeyEdits((m) => ({ ...m, [engine.id]: null }))
      },
      needsKey,
      keyPrompt,
      messages,
      streaming,
      draft,
      setDraft,
      send: (text, opts) => void send(text, opts),
      newConversation: reset,
    }),
    [isOpen, onPage, send, engines, engine, depth, hosted, key, needsKey, keyPrompt, messages, streaming, draft, reset],
  )

  return (
    <CopilotContext.Provider value={api}>
      {children}
      {inApp && !onPage && panelWanted && (
        <Suspense fallback={null}>
          <CopilotPanel />
        </Suspense>
      )}
    </CopilotContext.Provider>
  )
}
