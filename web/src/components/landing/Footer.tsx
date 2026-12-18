import { Link } from 'react-router'
import { Logo } from '@/components/shell/Logo'
import { AUTHOR, GITHUB_URL, LINKEDIN_URL } from '@/config'

export function Footer() {
  return (
    <footer className="border-t bg-card">
      <div className="mx-auto flex max-w-6xl flex-col gap-6 px-5 py-10 sm:flex-row sm:items-start sm:justify-between sm:px-8">
        <div className="space-y-2">
          <Logo />
          <p className="max-w-md text-sm text-muted-foreground">
            All companies, people and numbers are synthetic. Orbitly is a fictional vendor; no real customer data is used.
          </p>
        </div>
        <div className="space-y-2 text-sm sm:text-right">
          <p>Built by {AUTHOR}.</p>
          <p className="flex gap-4 sm:justify-end">
            <Link to="/app/today" className="text-muted-foreground hover:text-foreground">
              Live demo
            </Link>
            <a href={GITHUB_URL} target="_blank" rel="noreferrer noopener" className="text-muted-foreground hover:text-foreground">
              GitHub
            </a>
            {LINKEDIN_URL && (
              <a href={LINKEDIN_URL} target="_blank" rel="noreferrer noopener" className="text-muted-foreground hover:text-foreground">
                LinkedIn
              </a>
            )}
          </p>
        </div>
      </div>
    </footer>
  )
}
