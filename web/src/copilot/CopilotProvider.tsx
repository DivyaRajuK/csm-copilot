import { type ReactNode, useMemo } from 'react'
import { useNavigate } from 'react-router'
import { CopilotContext, type CopilotApi } from './context'

/** Interim provider: routes asks to the Copilot page. Replaced by the streaming panel in Task 8. */
export function CopilotProvider({ children }: { children: ReactNode }) {
  const navigate = useNavigate()
  const api = useMemo<CopilotApi>(
    () => ({
      isOpen: false,
      open: () => navigate('/app/copilot'),
      close: () => {},
      ask: (text) => navigate(`/app/copilot?q=${encodeURIComponent(text)}`),
    }),
    [navigate],
  )
  return <CopilotContext.Provider value={api}>{children}</CopilotContext.Provider>
}
