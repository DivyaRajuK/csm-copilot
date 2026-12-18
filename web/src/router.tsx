import { createBrowserRouter, Navigate, Outlet } from 'react-router'
import { CopilotProvider } from '@/copilot/CopilotProvider'
import { LandingPage } from '@/pages/LandingPage'
import { NotFound } from '@/pages/NotFound'
import { RouteError } from '@/pages/RouteError'

function Root() {
  return (
    <CopilotProvider>
      <Outlet />
    </CopilotProvider>
  )
}

// Each app page is its own chunk, so the landing page doesn't download charts and tables it never shows.
export const router = createBrowserRouter([
  {
    element: <Root />,
    errorElement: <RouteError />,
    children: [
      { path: '/', element: <LandingPage /> },
      {
        path: '/app',
        lazy: () => import('@/components/shell/AppShell').then((m) => ({ Component: m.AppShell })),
        children: [
          { index: true, element: <Navigate to="/app/today" replace /> },
          { path: 'today', lazy: () => import('@/pages/TodayPage').then((m) => ({ Component: m.TodayPage })) },
          { path: 'portfolio', lazy: () => import('@/pages/PortfolioPage').then((m) => ({ Component: m.PortfolioPage })) },
          { path: 'accounts', lazy: () => import('@/pages/AccountsPage').then((m) => ({ Component: m.AccountsPage })) },
          { path: 'accounts/:slug', lazy: () => import('@/pages/AccountPage').then((m) => ({ Component: m.AccountPage })) },
          { path: 'growth', lazy: () => import('@/pages/GrowthPage').then((m) => ({ Component: m.GrowthPage })) },
          { path: 'copilot', lazy: () => import('@/copilot/CopilotPage').then((m) => ({ Component: m.CopilotPage })) },
          { path: '*', element: <NotFound /> },
        ],
      },
      { path: '*', element: <NotFound /> },
    ],
  },
])
