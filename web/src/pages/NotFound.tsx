import { Link } from 'react-router'
import { buttonVariants } from '@/components/ui/button'

export function NotFound({ title = "This page doesn't exist", body, backTo = '/app/today', backLabel = 'Go to Today' }: {
  title?: string
  body?: string
  backTo?: string
  backLabel?: string
}) {
  return (
    <div className="mx-auto flex max-w-md flex-col items-center gap-3 py-24 text-center">
      <h1 className="text-xl font-semibold">{title}</h1>
      {body && <p className="text-sm text-muted-foreground">{body}</p>}
      <Link to={backTo} className={buttonVariants({ variant: 'outline' })}>
        {backLabel}
      </Link>
    </div>
  )
}
