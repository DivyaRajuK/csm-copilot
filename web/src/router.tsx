import { createBrowserRouter, Navigate, Outlet } from 'react-router'
import { AppShell } from '@/components/shell/AppShell'
import { CopilotProvider } from '@/copilot/CopilotProvider'
import { AccountPage } from '@/pages/AccountPage'
import { AccountsPage } from '@/pages/AccountsPage'
import { GrowthPage } from '@/pages/GrowthPage'
import { NotFound } from '@/pages/NotFound'
import { Placeholder } from '@/pages/Placeholder'
import { PortfolioPage } from '@/pages/PortfolioPage'
import { RouteError } from '@/pages/RouteError'
import { TodayPage } from '@/pages/TodayPage'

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
    errorElement: <RouteError />,
    children: [
      { path: '/', element: <Placeholder title="CSM Copilot" /> },
      {
        path: '/app',
        element: <AppShell />,
        children: [
          { index: true, element: <Navigate to="/app/today" replace /> },
          { path: 'today', element: <TodayPage /> },
          { path: 'portfolio', element: <PortfolioPage /> },
          { path: 'accounts', element: <AccountsPage /> },
          { path: 'accounts/:slug', element: <AccountPage /> },
          { path: 'growth', element: <GrowthPage /> },
          { path: 'copilot', element: <Placeholder title="Copilot" /> },
          { path: '*', element: <NotFound /> },
        ],
      },
      { path: '*', element: <NotFound /> },
    ],
  },
])
