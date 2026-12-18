import { describe, expect, it } from 'vitest'
import { splitCitations } from './citations'

describe('splitCitations', () => {
  it('splits ticket and note citations out of the text', () => {
    expect(splitCitations('Risk [T-5101] and [note 2026-11-18].')).toEqual([
      { kind: 'text', text: 'Risk ' },
      { kind: 'cite', ref: 'T-5101' },
      { kind: 'text', text: ' and ' },
      { kind: 'cite', ref: 'note 2026-11-18' },
      { kind: 'text', text: '.' },
    ])
  })

  it('splits a comma-separated group into separate cites', () => {
    expect(splitCitations('[T-5101, T-5102]')).toEqual([
      { kind: 'cite', ref: 'T-5101' },
      { kind: 'cite', ref: 'T-5102' },
    ])
  })

  it('recognizes milestones and handoff commitments', () => {
    expect(splitCitations('[M-0404] [handoff CM-2]').filter((p) => p.kind === 'cite')).toEqual([
      { kind: 'cite', ref: 'M-0404' },
      { kind: 'cite', ref: 'handoff CM-2' },
    ])
  })

  it('leaves anything else in brackets as text', () => {
    expect(splitCitations('see [not a cite] here')).toEqual([{ kind: 'text', text: 'see [not a cite] here' }])
  })
})
