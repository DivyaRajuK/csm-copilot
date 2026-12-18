import { useQuery } from '@tanstack/react-query'
import { Children, type ReactNode, isValidElement, cloneElement } from 'react'
import { Link } from 'react-router'
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover'
import { Skeleton } from '@/components/ui/skeleton'
import { fetchSource } from '@/lib/api'
import { splitCitations } from '@/lib/citations'
import { shortDate } from '@/lib/format'

const KIND_LABEL = { ticket: 'Support ticket', milestone: 'Launch milestone', note: 'Activity note', handoff: 'Sales handoff commitment' }
const HIDE = new Set(['account_id', 'depends_on', 'blocked_since', 'is_first_value'])
const ISO_DATE = /^\d{4}-\d{2}-\d{2}$/

const humanize = (k: string) => (k.charAt(0).toUpperCase() + k.slice(1)).replace(/_/g, ' ')
const show = (v: unknown) => (typeof v === 'boolean' ? (v ? 'Yes' : 'No') : typeof v === 'string' && ISO_DATE.test(v) ? shortDate(v) : String(v))

function SourceBody({ refId, account }: { refId: string; account?: string }) {
  const q = useQuery({ queryKey: ['source', refId, account ?? ''], queryFn: () => fetchSource(refId, account) })
  if (q.isPending) return <Skeleton className="h-20 w-full" />
  if (q.isError)
    return (
      <p className="text-muted-foreground">
        {!account && /^(note|handoff) /i.test(refId)
          ? `More than one account has ${refId}. Open it from the account's page.`
          : `No record for ${refId} in the data.`}
      </p>
    )
  const entries = Object.entries(q.data.record).filter(([k, v]) => !HIDE.has(k) && v !== null && v !== '')
  return (
    <div className="space-y-2">
      <div className="text-xs text-muted-foreground">
        {KIND_LABEL[q.data.kind]}
        {q.data.account && (
          <>
            {' for '}
            <Link to={`/app/accounts/${q.data.account.slug}`} className="text-foreground underline-offset-2 hover:underline">
              {q.data.account.name}
            </Link>
          </>
        )}
      </div>
      <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-xs">
        {entries.map(([k, v]) => (
          <div key={k} className="contents">
            <dt className="text-muted-foreground">{humanize(k)}</dt>
            <dd className="break-words">{show(v)}</dd>
          </div>
        ))}
      </dl>
    </div>
  )
}

/** An inline citation. Click it to see the record it points at. */
export function CitationChip({ refId, account }: { refId: string; account?: string }) {
  return (
    <Popover>
      <PopoverTrigger
        className="mx-0.5 inline-flex items-baseline rounded border border-primary/30 bg-primary/5 px-1 align-baseline text-[0.75em] font-medium text-primary tabular hover:bg-primary/10 focus-visible:ring-2 focus-visible:ring-ring/50 focus-visible:outline-none"
        aria-label={`Source ${refId}`}
      >
        {refId}
      </PopoverTrigger>
      <PopoverContent className="w-80">
        <div className="font-medium">{refId}</div>
        <SourceBody refId={refId} account={account} />
      </PopoverContent>
    </Popover>
  )
}

/** Replace citation text like [T-5101] inside rendered Markdown children with chips. */
export function withCitations(children: ReactNode, account?: string): ReactNode {
  return Children.map(children, (child) => {
    if (typeof child === 'string') {
      const parts = splitCitations(child)
      if (parts.length === 1 && parts[0].kind === 'text') return child
      return parts.map((p, i) => (p.kind === 'text' ? p.text : <CitationChip key={i} refId={p.ref} account={account} />))
    }
    if (isValidElement<{ children?: ReactNode }>(child) && child.props.children !== undefined && typeof child.type === 'string' && child.type !== 'code') {
      return cloneElement(child, undefined, withCitations(child.props.children, account))
    }
    return child
  })
}
