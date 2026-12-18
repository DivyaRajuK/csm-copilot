import { describe, expect, it } from 'vitest'
import { readEvents } from './sse'

function chunked(parts: string[]): Response {
  const enc = new TextEncoder()
  const body = new ReadableStream<Uint8Array>({
    start(c) {
      parts.forEach((p) => c.enqueue(enc.encode(p)))
      c.close()
    },
  })
  return new Response(body)
}

const ev = (event: string, data: unknown) => `event: ${event}\ndata: ${JSON.stringify(data)}\n\n`

describe('readEvents', () => {
  it('yields events in order even when one is split across chunks', async () => {
    const whole = ev('tool_call', { name: 'get_portfolio_risk', args: {} }) +
      ev('answer', { text: 'Hi [T-5101]', model: 'fake', input_tokens: 1, output_tokens: 2 }) +
      ev('done', { conversation_id: 'abc', new_conversation: true })
    const cut = whole.indexOf('Hi [T-')
    const out = []
    for await (const e of readEvents(chunked([whole.slice(0, cut), whole.slice(cut)]))) out.push(e)
    expect(out.map((e) => e.type)).toEqual(['tool_call', 'answer', 'done'])
    expect(out[1]).toMatchObject({ type: 'answer', text: 'Hi [T-5101]' })
    expect(out[2]).toMatchObject({ conversation_id: 'abc', new_conversation: true })
  })

  it('handles CRLF line endings and ignores unknown events', async () => {
    const raw = 'event: ping\r\ndata: {}\r\n\r\nevent: error\r\ndata: {"hint":"h","detail":"d"}\r\n\r\n'
    const out = []
    for await (const e of readEvents(chunked([raw]))) out.push(e)
    expect(out).toEqual([{ type: 'error', hint: 'h', detail: 'd' }])
  })
})
