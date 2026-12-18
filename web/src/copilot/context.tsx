import { createContext, useContext } from 'react'
import type { Engine } from '@/lib/types'

export interface ToolUse {
  name: string
  args: Record<string, unknown>
}

export interface ChatMessage {
  id: string
  role: 'user' | 'assistant'
  text: string
  status: 'streaming' | 'done' | 'error'
  tools: ToolUse[]
  /** Account the ask was about, so citations resolve against it. */
  accountSlug?: string
  engineLabel?: string
  usage?: { model: string; input_tokens: number; output_tokens: number }
  error?: { hint: string; detail: string }
  /** The server had to start over (restart or an hour idle). */
  restarted?: boolean
}

export type Depth = 'fast' | 'thorough'

export interface CopilotApi {
  isOpen: boolean
  open(): void
  close(): void
  /** Open Copilot and send `text`; with no key yet, prefill it and ask for the key instead. */
  ask(text: string, opts?: { accountSlug?: string }): void

  engines: Engine[]
  engine: Engine | undefined
  setEngine(id: Engine['id']): void
  depth: Depth
  setDepth(d: Depth): void
  hosted: boolean

  key: string | null
  saveKey(value: string): void
  forgetKey(): void
  /** True when the server needs a key from this browser before it can chat. */
  needsKey: boolean
  keyPrompt: boolean

  messages: ChatMessage[]
  streaming: boolean
  draft: string
  setDraft(text: string): void
  send(text: string, opts?: { accountSlug?: string }): void
  newConversation(): void
}

export const CopilotContext = createContext<CopilotApi | null>(null)

export function useCopilot(): CopilotApi {
  const ctx = useContext(CopilotContext)
  if (!ctx) throw new Error('useCopilot must be used inside <CopilotProvider>')
  return ctx
}
