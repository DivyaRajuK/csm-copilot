// Shapes returned by the FastAPI backend (csm_copilot/api/views.py). Every number is computed there.

export type Tier = 'Green' | 'Yellow' | 'Red'
export type Gate = 'Ready' | 'Nurture' | 'Not now' | 'No signal' | 'Not live'

export interface Engine {
  id: 'claude' | 'gemini' | 'openai' | 'fake'
  label: string
  key_help: string
}

export interface Meta {
  as_of: string
  vendor: string
  disclaimer: string
  hosted: boolean
  engines: Engine[]
}

export interface LaunchDates {
  stage: string
  kickoff: string | null
  baseline_go_live: string | null
  forecast_go_live: string | null
  actual_go_live: string | null
  go_live_slip_days: number | null
  days_to_forecast_go_live: number | null
}

export interface AccountScore {
  account_id: string
  slug: string
  name: string
  stage: 'Onboarding' | 'Implementation' | 'Adoption' | string
  model: 'Account health' | 'Launch health'
  arr: number
  renewal: string
  days_to_renewal: number
  score: number
  tier: Tier
  at_risk: boolean
  components: Record<string, string>
  positive_drivers: string[]
  negative_drivers: string[]
  commercial_flags: string[]
  expansion_signals: string[]
  segment: string
  industry: string
  plan: string
  seats: number
  launch?: LaunchDates
}

export interface RenewingAccount extends AccountScore {
  crm_stage: string
}

export interface Kpi {
  value: number
  label: string
  sublabel: string
  crm_arr?: number
}

export interface Signal {
  type: string
  detail: string
  evidence: string[]
  motion: string
  est_arr: number
  sizing: string
  in_crm: string | null
}

export interface Contraction {
  type: string
  detail: string
  arr_exposed?: number | null
}

export interface ExpansionRow {
  account_id: string
  slug: string
  name: string
  stage: string
  arr: number
  health: number
  tier: Tier
  score: number | null
  gate: Gate
  gate_reason: string
  est_new_arr: number
  crm_arr: number
  signals: Signal[]
  contraction: Contraction[]
  renewal: string
  days_to_renewal: number
}

export interface Portfolio {
  total_arr: number
  arr_by_segment: { segment: string; arr: number }[]
  arr_by_tier: { tier: Tier; arr: number }[]
  accounts: AccountScore[]
  renewing: RenewingAccount[]
  expansion: ExpansionRow[]
  kpis: Record<'book' | 'arr_at_risk' | 'accounts_at_risk' | 'renewing_90' | 'expansion', Kpi>
}

export interface Account {
  account_id: string
  name: string
  industry: string
  segment: string
  arr: number
  seats: number
  plan: string
  start: string
  renewal: string
  logo_rights: string
}

export interface UsageMonth {
  month: string
  seats_purchased: number
  monthly_active_users: number
  sessions: number
  dashboards_users: number
  workflow_automation_users: number
  integrations_users: number
  ai_insights_users: number
  mobile_users: number
}

export interface Contact {
  contact_id: string
  name: string
  title: string
  sentiment: string
  role: string
  status: string
  last_touch: string | null
  advocate: string
}

export interface Ticket {
  ticket_id: string
  opened: string
  closed: string | null
  priority: string
  category: string
  subject: string
  status: string
  csat: number | null
}

export interface NpsResponse {
  respondent: string
  date: string
  score: number
  verbatim: string
}

export interface Note {
  date: string
  type: string
  author: string
  summary: string
}

export interface Milestone {
  milestone_id: string
  phase: string
  name: string
  owner_side: string
  owner_contact: string
  baseline_due: string
  due: string
  completed: string | null
  status: string
  blocker: string | null
  is_first_value: number | boolean
}

export interface AdvocacyContact {
  contact_id: string
  name: string
  title: string
  role: string
  readiness: number
  eligible_for: string[]
  not_eligible_because: string[]
}

export interface Advocacy {
  name: string
  slug?: string
  health: number
  tier: Tier
  logo_rights: string
  eligible: boolean
  excluded_because: string[]
  guardrails: string[]
  best: { contact: string; ask: string; readiness: number } | null
  contacts: AdvocacyContact[]
}

export interface BenchRow extends Advocacy {
  slug: string
  segment: string
  industry: string
  summary: { ask: string; contact: string | null; readiness: number; guardrail: string }
}

export interface AccountDetail {
  account: Account
  slug: string
  score: AccountScore
  upcoming_meetings: { type: string; date: string }[]
  usage_12m: UsageMonth[]
  contacts: Contact[]
  tickets: Ticket[]
  nps: NpsResponse[]
  notes: Note[]
  avg_nps: number | null
  feature_adoption: { area: string; label: string; users: number; share: number; month: string }[]
  components: { component: string; points: number; max: number }[]
  milestones?: Milestone[]
  expansion?: ExpansionRow
  advocacy?: Advocacy
}

export type When = 'Today' | 'This week' | 'Coming up'

export interface PlanTask {
  id: string
  when: When
  priority: number
  category: string
  account: string
  account_id: string
  slug: string | null
  arr: number
  action: string
  why: string
  evidence: string[]
  due: string | null
  ask: string | null
}

export interface DailyPlan {
  date: string
  weekday: string
  data_as_of: string
  headline: string
  counts: Record<When, number>
  arr_touched_today: number
  tasks: PlanTask[]
  method: string
}

export interface ExpansionView {
  rows: ExpansionRow[]
  totals: { ready: { new_arr: number; accounts: number }; nurture: { new_arr: number; accounts: number }; crm_arr: number }
  contraction: (Contraction & { name: string; slug: string })[]
}

export interface SourceRecord {
  kind: 'ticket' | 'milestone' | 'note' | 'handoff'
  ref: string
  record: Record<string, unknown>
  /** The account the record belongs to, for notes and handoff commitments. */
  account?: { name: string; slug: string }
}
