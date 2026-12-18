import { ArrowDown, ArrowUp } from 'lucide-react'
import { type ReactNode, useMemo, useState } from 'react'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { type SortDir, sortRows } from '@/lib/filters'
import { cn } from '@/lib/utils'

export interface Column<T> {
  key: string
  header: string
  /** Field to sort by; omit to make the column unsortable. */
  sortBy?: keyof T
  align?: 'left' | 'right'
  className?: string
  cell: (row: T) => ReactNode
}

export function SortableTable<T>({ rows, columns, rowKey, initialSort, onRowClick, empty = 'Nothing to show.' }: {
  rows: T[]
  columns: Column<T>[]
  rowKey: (row: T) => string
  initialSort?: { key: keyof T; dir: SortDir }
  onRowClick?: (row: T) => void
  empty?: ReactNode
}) {
  const [sort, setSort] = useState(initialSort)
  const sorted = useMemo(() => (sort ? sortRows(rows, sort.key, sort.dir) : rows), [rows, sort])

  const toggle = (key: keyof T) =>
    setSort((s) => (s?.key === key ? { key, dir: s.dir === 'asc' ? 'desc' : 'asc' } : { key, dir: 'asc' }))

  return (
    <Table>
      <TableHeader>
        <TableRow className="hover:bg-transparent">
          {columns.map((c) => {
            const active = sort && c.sortBy && sort.key === c.sortBy
            return (
              <TableHead
                key={c.key}
                className={cn('text-xs font-medium text-muted-foreground first:pl-5 last:pr-5', c.align === 'right' && 'text-right', c.className)}
                aria-sort={active ? (sort.dir === 'asc' ? 'ascending' : 'descending') : undefined}
              >
                {c.sortBy ? (
                  <button
                    type="button"
                    onClick={() => toggle(c.sortBy!)}
                    className={cn('inline-flex items-center gap-1 hover:text-foreground', active && 'text-foreground')}
                  >
                    {c.header}
                    {active && (sort.dir === 'asc' ? <ArrowUp className="size-3" /> : <ArrowDown className="size-3" />)}
                  </button>
                ) : (
                  c.header
                )}
              </TableHead>
            )
          })}
        </TableRow>
      </TableHeader>
      <TableBody>
        {sorted.length === 0 && (
          <TableRow>
            <TableCell colSpan={columns.length} className="py-8 text-center text-muted-foreground">
              {empty}
            </TableCell>
          </TableRow>
        )}
        {sorted.map((row) => (
          <TableRow key={rowKey(row)} onClick={onRowClick ? () => onRowClick(row) : undefined} className={cn(onRowClick && 'cursor-pointer')}>
            {columns.map((c) => (
              <TableCell key={c.key} className={cn('first:pl-5 last:pr-5', c.align === 'right' && 'text-right tabular', c.className)}>
                {c.cell(row)}
              </TableCell>
            ))}
          </TableRow>
        ))}
      </TableBody>
    </Table>
  )
}
