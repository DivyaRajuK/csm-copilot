import { type Column, SortableTable } from '@/components/SortableTable'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { shortDate } from '@/lib/format'
import { cn } from '@/lib/utils'
import type { AccountDetail, Contact, Ticket } from '@/lib/types'

const SENTIMENT: Record<string, string> = {
  Champion: 'bg-tier-green-soft',
  Supporter: 'bg-tier-green-soft',
  Detractor: 'bg-tier-red-soft',
  Skeptic: 'bg-tier-yellow-soft',
}

const CONTACT_COLUMNS: Column<Contact>[] = [
  { key: 'name', header: 'Name', sortBy: 'name', className: 'font-medium', cell: (c) => c.name },
  { key: 'title', header: 'Title', sortBy: 'title', className: 'min-w-48 whitespace-normal', cell: (c) => c.title },
  { key: 'role', header: 'Role', sortBy: 'role', cell: (c) => c.role },
  {
    key: 'sentiment', header: 'Sentiment', sortBy: 'sentiment',
    cell: (c) => <span className={cn('rounded-full px-2 py-0.5 text-xs', SENTIMENT[c.sentiment] ?? 'bg-muted')}>{c.sentiment}</span>,
  },
  { key: 'status', header: 'Status', sortBy: 'status', cell: (c) => c.status.charAt(0).toUpperCase() + c.status.slice(1) },
  { key: 'touch', header: 'Last touch', sortBy: 'last_touch', className: 'whitespace-nowrap', cell: (c) => (c.last_touch ? shortDate(c.last_touch) : 'Never') },
  { key: 'advocate', header: 'Advocate', sortBy: 'advocate', cell: (c) => c.advocate },
]

const TICKET_COLUMNS: Column<Ticket>[] = [
  { key: 'id', header: 'Ticket', sortBy: 'ticket_id', className: 'tabular text-muted-foreground', cell: (t) => t.ticket_id },
  { key: 'opened', header: 'Opened', sortBy: 'opened', className: 'whitespace-nowrap', cell: (t) => shortDate(t.opened) },
  { key: 'closed', header: 'Closed', sortBy: 'closed', className: 'whitespace-nowrap', cell: (t) => (t.closed ? shortDate(t.closed) : '') },
  { key: 'priority', header: 'Priority', sortBy: 'priority', cell: (t) => <span className={cn(t.priority === 'P1' && 'font-semibold')}>{t.priority}</span> },
  { key: 'category', header: 'Category', sortBy: 'category', cell: (t) => t.category },
  { key: 'subject', header: 'Subject', className: 'min-w-64 whitespace-normal', cell: (t) => t.subject },
  { key: 'status', header: 'Status', sortBy: 'status', cell: (t) => t.status.charAt(0).toUpperCase() + t.status.slice(1) },
  { key: 'csat', header: 'CSAT (1-5)', sortBy: 'csat', align: 'right', cell: (t) => t.csat ?? '' },
]

export function AccountTabs({ d }: { d: AccountDetail }) {
  return (
    <Tabs defaultValue="stakeholders" className="rounded-xl border bg-card">
      <div className="overflow-x-auto border-b px-3 pt-3 pb-2">
        <TabsList>
          <TabsTrigger value="stakeholders">Stakeholders ({d.contacts.length})</TabsTrigger>
          <TabsTrigger value="tickets">Support tickets ({d.tickets.length})</TabsTrigger>
          <TabsTrigger value="feedback">Customer feedback ({d.nps.length})</TabsTrigger>
          <TabsTrigger value="notes">Activity notes ({d.notes.length})</TabsTrigger>
        </TabsList>
      </div>
      <TabsContent value="stakeholders">
        <SortableTable rows={d.contacts} rowKey={(c) => c.contact_id} columns={CONTACT_COLUMNS} />
      </TabsContent>
      <TabsContent value="tickets">
        <SortableTable rows={d.tickets} rowKey={(t) => t.ticket_id} columns={TICKET_COLUMNS} empty="No support tickets yet." />
      </TabsContent>
      <TabsContent value="feedback" className="divide-y">
        {d.nps.length === 0 && <p className="p-5 text-sm text-muted-foreground">No survey responses yet.</p>}
        {d.nps.map((r) => (
          <figure key={r.respondent + r.date} className="px-5 py-4">
            <figcaption className="text-sm">
              <span className="tabular font-semibold">{r.score}/10</span>
              <span className="text-muted-foreground">, {r.respondent}, {shortDate(r.date)}</span>
            </figcaption>
            <blockquote className="mt-1.5 border-l-2 pl-3 text-sm text-muted-foreground">{r.verbatim}</blockquote>
          </figure>
        ))}
      </TabsContent>
      <TabsContent value="notes" className="divide-y">
        {d.notes.length === 0 && <p className="p-5 text-sm text-muted-foreground">No activity notes yet.</p>}
        {d.notes.map((n) => (
          <article key={n.date + n.type + n.author} className="px-5 py-4 text-sm">
            <div>
              <span className="font-medium">{shortDate(n.date)}, {n.type}</span>
              <span className="text-muted-foreground"> ({n.author})</span>
            </div>
            <p className="mt-1 max-w-3xl leading-relaxed">{n.summary}</p>
          </article>
        ))}
      </TabsContent>
    </Tabs>
  )
}
