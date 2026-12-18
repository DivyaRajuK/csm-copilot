import { describe, expect, it } from 'vitest'
import { filterAccounts, sortRows } from '@/lib/filters'
import type { AccountScore } from '@/lib/types'
import fixture from '@/test/accounts.fixture.json'

const rows = fixture as unknown as AccountScore[]
const names = (r: AccountScore[]) => r.map((a) => a.name).sort()

describe('filterAccounts', () => {
  it('matches the search text against the account name, ignoring case', () => {
    expect(names(filterAccounts(rows, { q: 'river' }))).toEqual(['Riverbend Health'])
  })

  it('keeps only at-risk accounts when asked', () => {
    expect(filterAccounts(rows, { atRisk: true })).toHaveLength(5)
  })

  it('filters by lifecycle stage', () => {
    expect(names(filterAccounts(rows, { stage: 'Implementation' }))).toEqual(['Copperleaf Retail Group', 'Lumen Ridge Insurance'])
  })

  it('combines filters', () => {
    expect(names(filterAccounts(rows, { tier: 'Red', atRisk: true })).length).toBeGreaterThan(0)
    expect(filterAccounts(rows, { tier: 'Green', atRisk: true }).every((a) => a.tier === 'Green' && a.at_risk)).toBe(true)
  })

  it('returns everything with no filters', () => {
    expect(filterAccounts(rows, {})).toHaveLength(14)
  })
})

describe('sortRows', () => {
  it('sorts by a numeric column in either direction without mutating the input', () => {
    const before = rows.map((r) => r.name)
    const asc = sortRows(rows, 'score', 'asc')
    expect(asc[0].score).toBeLessThanOrEqual(asc[asc.length - 1].score)
    expect(sortRows(rows, 'arr', 'desc')[0].arr).toBe(Math.max(...rows.map((r) => r.arr)))
    expect(rows.map((r) => r.name)).toEqual(before)
  })

  it('sorts text columns alphabetically', () => {
    expect(sortRows(rows, 'name', 'asc')[0].name.localeCompare(sortRows(rows, 'name', 'asc')[1].name)).toBeLessThan(0)
  })
})
