import { describe, expect, it } from 'vitest'
import { money, monthLabel, pct, shortDate } from './format'

describe('money', () => {
  it('shows thousands as K and millions with two decimals, like the CLI', () => {
    expect(money(186000)).toBe('$186K')
    expect(money(1534000)).toBe('$1.53M')
    expect(money(0)).toBe('$0K')
  })
})

describe('shortDate', () => {
  it('formats an ISO date without shifting it a day in any time zone', () => {
    expect(shortDate('2026-12-09')).toBe('Dec 9, 2026')
  })
})

describe('pct', () => {
  it('rounds a share to a whole percent', () => {
    expect(pct(0.264)).toBe('26%')
  })
})

describe('monthLabel', () => {
  it('labels a usage month briefly for an axis and fully for a tooltip', () => {
    expect(monthLabel('2026-11')).toBe("Nov '26")
    expect(monthLabel('2026-11', true)).toBe('November 2026')
  })
})
