import { Link } from 'react-router'
import { Footer } from '@/components/landing/Footer'
import { Hero } from '@/components/landing/Hero'
import { HowItWorks } from '@/components/landing/HowItWorks'
import { Lifecycle } from '@/components/landing/Lifecycle'
import { Problem } from '@/components/landing/Problem'
import { Traps } from '@/components/landing/Traps'
import { Logo } from '@/components/shell/Logo'
import { buttonVariants } from '@/components/ui/button'
import { GITHUB_URL } from '@/config'

export function LandingPage() {
  return (
    <div className="min-h-svh bg-background text-foreground">
      <header className="sticky top-0 z-30 border-b border-transparent bg-background/85 backdrop-blur supports-[backdrop-filter]:bg-background/70">
        <nav className="mx-auto flex h-14 max-w-6xl items-center justify-between gap-4 px-5 sm:px-8" aria-label="Main">
          <Link to="/" aria-label="CSM Copilot home">
            <Logo />
          </Link>
          <div className="flex items-center gap-1 sm:gap-2">
            <a href="#how-it-works" className="hidden rounded-md px-3 py-1.5 text-sm text-muted-foreground hover:text-foreground md:block">
              How it works
            </a>
            <a href="#traps" className="hidden rounded-md px-3 py-1.5 text-sm text-muted-foreground hover:text-foreground md:block">
              The traps
            </a>
            <a href={GITHUB_URL} target="_blank" rel="noreferrer noopener" className="hidden rounded-md px-3 py-1.5 text-sm text-muted-foreground hover:text-foreground sm:block">
              GitHub
            </a>
            <Link to="/app/today" className={buttonVariants({ size: 'sm' })}>
              Open the demo
            </Link>
          </div>
        </nav>
      </header>
      <main>
        <Hero />
        <Problem />
        <HowItWorks />
        <Traps />
        <Lifecycle />
      </main>
      <Footer />
    </div>
  )
}
