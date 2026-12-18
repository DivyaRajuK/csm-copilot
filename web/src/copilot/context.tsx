import { createContext, useContext } from 'react'

export interface CopilotApi {
  isOpen: boolean
  open(): void
  close(): void
  /** Open Copilot and send `text` (or prefill it when no key is set). */
  ask(text: string, opts?: { accountSlug?: string }): void
}

export const CopilotContext = createContext<CopilotApi | null>(null)

export function useCopilot(): CopilotApi {
  const ctx = useContext(CopilotContext)
  if (!ctx) throw new Error('useCopilot must be used inside <CopilotProvider>')
  return ctx
}
