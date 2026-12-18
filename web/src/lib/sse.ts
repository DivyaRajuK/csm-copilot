export type ChatEvent =
  | { type: 'tool_call'; name: string; args: Record<string, unknown> }
  | { type: 'answer'; text: string; model: string; input_tokens: number; output_tokens: number }
  | { type: 'error'; hint: string; detail: string }
  | { type: 'done'; conversation_id: string; new_conversation: boolean }

const KNOWN = new Set(['tool_call', 'answer', 'error', 'done'])

/** Parse a Server-Sent Events body into chat events. Tolerates events split across chunks and CRLF line ends. */
export async function* readEvents(res: Response): AsyncGenerator<ChatEvent> {
  if (!res.body) return
  const reader = res.body.getReader()
  const decoder = new TextDecoder()
  let buf = ''
  const parse = (block: string): ChatEvent | null => {
    let event = 'message'
    const data: string[] = []
    for (const line of block.split('\n')) {
      if (line.startsWith('event:')) event = line.slice(6).trim()
      else if (line.startsWith('data:')) data.push(line.slice(5).trimStart())
    }
    if (!KNOWN.has(event) || !data.length) return null
    try {
      return { type: event, ...JSON.parse(data.join('\n')) } as ChatEvent
    } catch {
      return null
    }
  }
  for (;;) {
    const { done, value } = await reader.read()
    if (value) buf += decoder.decode(value, { stream: true }).replace(/\r\n/g, '\n')
    let i
    while ((i = buf.indexOf('\n\n')) >= 0) {
      const e = parse(buf.slice(0, i))
      buf = buf.slice(i + 2)
      if (e) yield e
    }
    if (done) {
      const e = buf.trim() ? parse(buf) : null
      if (e) yield e
      return
    }
  }
}
