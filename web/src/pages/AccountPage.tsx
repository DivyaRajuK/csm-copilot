import { useParams } from 'react-router'
import { QueryState } from '@/components/QueryState'
import { AccountHeader, isPreLive } from '@/components/account/AccountHeader'
import { AccountTabs } from '@/components/account/AccountTabs'
import { GrowthSummary } from '@/components/account/GrowthSummary'
import { LaunchPlan } from '@/components/account/LaunchPlan'
import { ScoreBreakdown, WorkingAndWatch } from '@/components/account/ScoreBreakdown'
import { UsagePanels } from '@/components/account/UsageCharts'
import { ApiError, useAccount } from '@/lib/api'
import { NotFound } from './NotFound'

export function AccountPage() {
  const { slug = '' } = useParams()
  const query = useAccount(slug)

  if (query.error instanceof ApiError && query.error.status === 404) {
    return (
      <NotFound
        title={`No account called "${slug}"`}
        body="It may have been renamed, or the link is wrong. Every account is listed on the Accounts page."
        backTo="/app/accounts"
        backLabel="See all accounts"
      />
    )
  }

  return (
    <QueryState query={query}>
      {(d) => (
        <div className="space-y-6">
          <AccountHeader d={d} />
          <div className="grid gap-4 lg:grid-cols-3">
            <WorkingAndWatch d={d} />
            <ScoreBreakdown d={d} />
          </div>
          {isPreLive(d) ? <LaunchPlan d={d} /> : <GrowthSummary d={d} />}
          <UsagePanels d={d} />
          <AccountTabs d={d} />
        </div>
      )}
    </QueryState>
  )
}
