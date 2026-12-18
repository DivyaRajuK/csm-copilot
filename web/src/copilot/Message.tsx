import { Check, ChevronRight, Copy, Download, Info, LoaderCircle, TriangleAlert } from 'lucide-react'
import { type ReactNode, useState } from 'react'
import ReactMarkdown, { type Components } from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { Button } from '@/components/ui/button'
import { withCitations } from './CitationChip'
import type { ChatMessage } from './context'

function markdownComponents(account?: string): Components {
  const cite = (Tag: 'p' | 'li' | 'td' | 'th' | 'strong' | 'em' | 'h1' | 'h2' | 'h3' | 'h4') =>
    ({ children }: { children?: ReactNode }) => <Tag>{withCitations(children, account)}</Tag>
  return {
    p: cite('p'), li: cite('li'), td: cite('td'), th: cite('th'), strong: cite('strong'), em: cite('em'),
    h1: cite('h3'), h2: cite('h3'), h3: cite('h4'), h4: cite('h4'),
    table: ({ children }) => (
      <div className="my-3 overflow-x-auto rounded-lg border">
        <table>{children}</table>
      </div>
    ),
    a: ({ children, href }) => (
      <a href={href} target="_blank" rel="noreferrer noopener" className="text-primary underline underline-offset-2">
        {children}
      </a>
    ),
  }
}

function slugFile(text: string) {
  return text.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 48) || 'copilot-answer'
}

function AnswerActions({ text, question }: { text: string; question?: string }) {
  const [copied, setCopied] = useState(false)
  const copy = async () => {
    await navigator.clipboard.writeText(text)
    setCopied(true)
    setTimeout(() => setCopied(false), 1500)
  }
  const download = () => {
    const url = URL.createObjectURL(new Blob([text], { type: 'text/markdown' }))
    Object.assign(document.createElement('a'), { href: url, download: `${slugFile(question ?? '')}.md` }).click()
    URL.revokeObjectURL(url)
  }
  return (
    <span className="flex gap-1">
      <Button variant="ghost" size="xs" onClick={copy} className="gap-1 text-muted-foreground">
        {copied ? <Check /> : <Copy />} {copied ? 'Copied' : 'Copy'}
      </Button>
      <Button variant="ghost" size="xs" onClick={download} className="gap-1 text-muted-foreground">
        <Download /> Download
      </Button>
    </span>
  )
}

function ToolList({ tools, live }: { tools: ChatMessage['tools']; live: boolean }) {
  if (!tools.length) return null
  return (
    <details className="group text-xs text-muted-foreground" open={live || undefined}>
      <summary className="flex cursor-pointer list-none items-center gap-1 [&::-webkit-details-marker]:hidden">
        <ChevronRight className="size-3.5 transition-transform group-open:rotate-90" aria-hidden />
        Used {tools.length} data {tools.length === 1 ? 'tool' : 'tools'}
      </summary>
      <ul className="mt-1.5 space-y-0.5 pl-5">
        {tools.map((t, i) => (
          <li key={i} className="font-mono text-[0.7rem]">
            {t.name}
            {Object.keys(t.args).length > 0 && <span className="opacity-70">({Object.values(t.args).map(String).join(', ')})</span>}
          </li>
        ))}
      </ul>
    </details>
  )
}

export function Message({ m, question }: { m: ChatMessage; question?: string }) {
  if (m.role === 'user') {
    return (
      <div className="flex justify-end">
        <div className="max-w-[85%] rounded-2xl rounded-br-md bg-muted px-3.5 py-2 text-sm whitespace-pre-wrap">{m.text}</div>
      </div>
    )
  }
  return (
    <div className="space-y-2">
      {m.restarted && (
        <p className="flex items-center gap-1.5 text-xs text-muted-foreground">
          <Info className="size-3.5" aria-hidden /> Started a new conversation; Copilot doesn't remember the earlier messages.
        </p>
      )}
      {m.status === 'streaming' && (
        <p className="flex items-center gap-2 text-sm text-muted-foreground" role="status">
          <LoaderCircle className="size-4 animate-spin motion-reduce:animate-none" aria-hidden />
          Pulling account data with {m.engineLabel}…
        </p>
      )}
      <ToolList tools={m.tools} live={m.status === 'streaming'} />
      {m.status === 'error' && m.error && (
        <div className="rounded-lg border border-tier-red/30 bg-tier-red-soft px-3.5 py-2.5 text-sm" role="alert">
          <p className="flex gap-2">
            <TriangleAlert className="mt-0.5 size-4 shrink-0 text-tier-red" aria-hidden />
            {m.error.hint}
          </p>
          {m.error.detail && (
            <details className="mt-1.5 pl-6 text-xs text-muted-foreground">
              <summary className="cursor-pointer">Details</summary>
              <p className="mt-1 break-words font-mono">{m.error.detail}</p>
            </details>
          )}
        </div>
      )}
      {m.status === 'done' && (
        <>
          <div className="prose-chat text-sm">
            <ReactMarkdown remarkPlugins={[remarkGfm]} components={markdownComponents(m.accountSlug)}>
              {m.text}
            </ReactMarkdown>
          </div>
          <div className="flex flex-wrap items-center justify-between gap-2 border-t pt-1.5">
            {m.usage && (
              <span className="tabular text-xs text-muted-foreground">
                {m.usage.model}, {m.usage.input_tokens.toLocaleString('en-US')} in, {m.usage.output_tokens.toLocaleString('en-US')} out
              </span>
            )}
            <AnswerActions text={m.text} question={question} />
          </div>
        </>
      )}
    </div>
  )
}
