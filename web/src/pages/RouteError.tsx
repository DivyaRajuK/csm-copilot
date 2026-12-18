import { Link, isRouteErrorResponse, useRouteError } from 'react-router'
import { buttonVariants } from '@/components/ui/button'

/** Shown when a page throws while rendering. Says what happened and how to get back, never a stack trace. */
export function RouteError() {
  const error = useRouteError()
  if (import.meta.env.DEV) console.error(error)
  const notFound = isRouteErrorResponse(error) && error.status === 404
  return (
    <div className="mx-auto flex min-h-svh max-w-md flex-col items-center justify-center gap-3 px-6 text-center">
      <h1 className="text-xl font-semibold">{notFound ? "This page doesn't exist" : 'This page hit an error'}</h1>
      <p className="text-sm text-muted-foreground">
        {notFound ? 'Check the address, or start from Today.' : 'Reload to try again. If it keeps happening, start from Today.'}
      </p>
      <div className="flex gap-2">
        {!notFound && (
          <button type="button" className={buttonVariants({ variant: 'outline' })} onClick={() => window.location.reload()}>
            Reload
          </button>
        )}
        <Link to="/app/today" className={buttonVariants()}>
          Go to Today
        </Link>
      </div>
    </div>
  )
}
