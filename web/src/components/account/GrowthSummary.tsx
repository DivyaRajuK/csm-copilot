import { ShieldAlert, Sparkles, TrendingDown, TrendingUp } from 'lucide-react'
import { GateBadge } from '@/components/GateBadge'
import { Panel } from '@/components/PageHeader'
import { Button } from '@/components/ui/button'
import { useCopilot } from '@/copilot/context'
import { money } from '@/lib/format'
import type { AccountDetail } from '@/lib/types'

export function GrowthSummary({ d }: { d: AccountDetail }) {
  const copilot = useCopilot()
  const exp = d.expansion
  const adv = d.advocacy
  if (!exp || !adv) return null

  return (
    <Panel
      title="Growth and advocacy"
      actions={
        exp.signals.length > 0 && (
          <Button variant="outline" size="sm" className="gap-1.5" onClick={() => copilot.ask(`Draft an AE business case for ${d.account.name}`, { accountSlug: d.slug })}>
            <Sparkles /> Draft the AE business case with Copilot
          </Button>
        )
      }
    >
      <div className="grid gap-6 md:grid-cols-2">
        <div className="space-y-3 text-sm">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-muted-foreground">Expansion</span>
            <GateBadge gate={exp.gate} />
            <span className="tabular text-muted-foreground">readiness {exp.score ?? 0}/100</span>
          </div>
          <p>{exp.gate_reason}</p>
          <ul className="space-y-3">
            {exp.signals.map((sg) => (
              <li key={sg.type} className="flex gap-2">
                <TrendingUp className="mt-0.5 size-4 shrink-0 text-primary" aria-hidden />
                <div>
                  <div><span className="font-medium">{sg.type}:</span> {sg.detail}</div>
                  <div className="text-muted-foreground">
                    {sg.motion}, about {money(sg.est_arr)}{sg.in_crm && `, in CRM as ${sg.in_crm}`}
                  </div>
                </div>
              </li>
            ))}
            {exp.contraction.map((c) => (
              <li key={c.type} className="flex gap-2">
                <TrendingDown className="mt-0.5 size-4 shrink-0 text-tier-yellow" aria-hidden />
                <div><span className="font-medium">{c.type}:</span> {c.detail}</div>
              </li>
            ))}
          </ul>
        </div>
        <div className="space-y-3 text-sm">
          <div className="text-muted-foreground">Advocacy</div>
          {adv.best ? (
            <p>
              <span className="font-medium">{adv.best.ask}</span> with {adv.best.contact}
              <span className="tabular text-muted-foreground">, readiness {adv.best.readiness}/100</span>
            </p>
          ) : adv.excluded_because.length ? (
            <p><span className="font-medium">Not now.</span> {adv.excluded_because.join('; ')}.</p>
          ) : (
            <p><span className="font-medium">Nurture.</span> No contact clears the bar yet.</p>
          )}
          <ul className="space-y-2">
            {adv.guardrails.map((g) => (
              <li key={g} className="flex gap-2"><ShieldAlert className="mt-0.5 size-4 shrink-0 text-tier-yellow" aria-hidden />{g}</li>
            ))}
          </ul>
        </div>
      </div>
    </Panel>
  )
}
