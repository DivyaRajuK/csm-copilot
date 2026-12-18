import { describe, expect, it } from 'vitest'
import { niceTicks } from './chart'

describe('niceTicks', () => {
  it('covers the max with at most six round steps starting at zero', () => {
    expect(niceTicks(250)).toEqual([0, 50, 100, 150, 200, 250])
    expect(niceTicks(233)).toEqual([0, 50, 100, 150, 200, 250])
    expect(niceTicks(97)).toEqual([0, 20, 40, 60, 80, 100])
    expect(niceTicks(1200)).toEqual([0, 250, 500, 750, 1000, 1250])
  })
  it('handles an empty or zero series', () => {
    expect(niceTicks(0)).toEqual([0, 1])
  })
})
