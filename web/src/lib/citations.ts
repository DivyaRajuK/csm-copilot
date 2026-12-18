export type Part = { kind: 'text'; text: string } | { kind: 'cite'; ref: string }

// One citation id: a ticket, a milestone, a dated note or a sales handoff commitment.
const ONE = String.raw`(?:T-\d+|M-\d+|note \d{4}-\d{2}-\d{2}|handoff CM-\d+)`
const GROUP = new RegExp(String.raw`\[(${ONE}(?:\s*,\s*${ONE})*)\]`, 'g')

/** Split answer text into plain text and citation refs. Brackets that hold anything else stay text. */
export function splitCitations(text: string): Part[] {
  const out: Part[] = []
  let last = 0
  for (const m of text.matchAll(GROUP)) {
    if (m.index > last) out.push({ kind: 'text', text: text.slice(last, m.index) })
    for (const ref of m[1].split(',')) out.push({ kind: 'cite', ref: ref.trim() })
    last = m.index + m[0].length
  }
  if (last < text.length) out.push({ kind: 'text', text: text.slice(last) })
  return out
}
