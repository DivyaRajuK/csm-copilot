import type { UseQueryResult } from '@tanstack/react-query'
import type { ReactNode } from 'react'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'

/** Renders children with the data once loaded; a skeleton while loading; a plain retry on error. */
export function QueryState<T>({ query, children, skeleton }: {
  query: UseQueryResult<T>
  children: (data: T) => ReactNode
  skeleton?: ReactNode
}) {
  if (query.isPending) {
    return (
      skeleton ?? (
        <div className="space-y-4" aria-busy="true" aria-label="Loading">
          <Skeleton className="h-8 w-64" />
          <Skeleton className="h-24 w-full" />
          <Skeleton className="h-64 w-full" />
        </div>
      )
    )
  }
  if (query.isError) {
    return (
      <div className="rounded-xl border bg-card p-6 text-sm">
        <p className="font-medium">Couldn't load this data.</p>
        <p className="mt-1 text-muted-foreground">The server didn't answer. Check your connection, then try again.</p>
        <Button variant="outline" size="sm" className="mt-4" onClick={() => query.refetch()}>
          Try again
        </Button>
      </div>
    )
  }
  return <>{children(query.data)}</>
}
