import { createBrowserRouter, Navigate, Outlet } from 'react-router'
import { AppShell } from '@/components/shell/AppShell'
import { CopilotProvider } from '@/copilot/CopilotProvider'
import { NotFound } from '@/pages/NotFound'
import { Placeholder } from '@/pages/Placeholder'

function Root() {
  return (
    <CopilotProvider>
      <Outlet />
    </CopilotProvider>
  )
}

export const router = createBrowserRouter([
  {
    element: <Root />,
    children: [
      { path: '/', element: <Placeholder title="CSM Copilot" /> },
      {
        path: '/app',
        element: <AppShell />,
        children: [
          { index: true, element: <Navigate to="/app/today" replace /> },
          { path: 'today', element: <Placeholder title="Today" /> },
          { path: 'portfolio', element: <Placeholder title="Portfolio" /> },
          { path: 'accounts', element: <Placeholder title="Accounts" /> },
          { path: 'accounts/:slug', element: <Placeholder title="Account" /> },
          { path: 'growth', element: <Placeholder title="Growth" /> },
          { path: 'copilot', element: <Placeholder title="Copilot" /> },
          { path: '*', element: <NotFound /> },
        ],
      },
      { path: '*', element: <NotFound /> },
    ],
  },
])
