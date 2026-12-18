import { beforeEach, describe, expect, it } from 'vitest'
import { loadDone, toggleDone } from './checklist'

describe('checklist', () => {
  beforeEach(() => localStorage.clear())

  it('toggling twice leaves a task not done', () => {
    toggleDone('2026-12-08', 'D-01')
    expect(toggleDone('2026-12-08', 'D-01').has('D-01')).toBe(false)
  })

  it('a ticked task survives a fresh load', () => {
    toggleDone('2026-12-08', 'D-01')
    expect(loadDone('2026-12-08').has('D-01')).toBe(true)
  })

  it('each date keeps its own list', () => {
    toggleDone('2026-12-08', 'D-01')
    expect(loadDone('2026-12-10').has('D-01')).toBe(false)
  })

  it('ignores a corrupted stored value', () => {
    localStorage.setItem('csm-copilot:done:2026-12-08', '{not json')
    expect(loadDone('2026-12-08').size).toBe(0)
  })
})
