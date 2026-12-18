import type { AccountScore } from './types'

export interface AccountFilter {
  q?: string
  stage?: string
  segment?: string
  tier?: string
  atRisk?: boolean
}

export function filterAccounts(rows: AccountScore[], f: AccountFilter): AccountScore[] {
  const q = f.q?.trim().toLowerCase()
  return rows.filter(
    (a) =>
      (!q || a.name.toLowerCase().includes(q)) &&
      (!f.stage || a.stage === f.stage) &&
      (!f.segment || a.segment === f.segment) &&
      (!f.tier || a.tier === f.tier) &&
      (!f.atRisk || a.at_risk),
  )
}

export type SortDir = 'asc' | 'desc'

/** A sorted copy. Numbers compare numerically, everything else as text. */
export function sortRows<T, K extends keyof T>(rows: T[], key: K, dir: SortDir): T[] {
  const sign = dir === 'asc' ? 1 : -1
  return [...rows].sort((a, b) => {
    const x = a[key]
    const y = b[key]
    if (typeof x === 'number' && typeof y === 'number') return (x - y) * sign
    return String(x ?? '').localeCompare(String(y ?? '')) * sign
  })
}
