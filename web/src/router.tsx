import { createBrowserRouter, Navigate, Outlet } from 'react-router'
import { AppShell } from '@/components/shell/AppShell'
import { CopilotPage } from '@/copilot/CopilotPage'
import { CopilotProvider } from '@/copilot/CopilotProvider'
import { AccountPage } from '@/pages/AccountPage'
import { AccountsPage } from '@/pages/AccountsPage'
import { GrowthPage } from '@/pages/GrowthPage'
import { LandingPage } from '@/pages/LandingPage'
import { NotFound } from '@/pages/NotFound'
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
      { path: '/', element: <LandingPage /> },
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
          { path: 'copilot', element: <CopilotPage /> },
          { path: '*', element: <NotFound /> },
        ],
      },
      { path: '*', element: <NotFound /> },
    ],
  },
])
