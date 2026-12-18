import { QueryClient, useQuery } from '@tanstack/react-query'
import type {
  AccountDetail, AccountScore, Advocacy, DailyPlan, ExpansionView, Meta, Portfolio, SourceRecord,
} from './types'

export class ApiError extends Error {
  status: number
  detail: unknown
  constructor(status: number, detail: unknown) {
    super(`API ${status}`)
    this.status = status
    this.detail = detail
  }
}

async function get<T>(path: string): Promise<T> {
  const res = await fetch(path, { headers: { Accept: 'application/json' } })
  if (!res.ok) {
    const body = await res.json().catch(() => null)
    throw new ApiError(res.status, body?.detail)
  }
  return res.json() as Promise<T>
}

async function getText(path: string): Promise<string> {
  const res = await fetch(path)
  if (!res.ok) throw new ApiError(res.status, null)
  return res.text()
}

export const api = { get, getText }

// The book of business is static, so fetched data never goes stale.
export const queryClient = new QueryClient({
  defaultOptions: { queries: { staleTime: Infinity, retry: (n, e) => !(e instanceof ApiError && e.status === 404) && n < 2 } },
})

export const useMeta = () => useQuery({ queryKey: ['meta'], queryFn: () => get<Meta>('/api/meta') })
export const usePortfolio = () => useQuery({ queryKey: ['portfolio'], queryFn: () => get<Portfolio>('/api/portfolio') })
export const useAccounts = () =>
  useQuery({ queryKey: ['accounts'], queryFn: () => get<{ accounts: AccountScore[] }>('/api/accounts').then((r) => r.accounts) })
export const useAccount = (slug: string) =>
  useQuery({ queryKey: ['account', slug], queryFn: () => get<AccountDetail>(`/api/accounts/${encodeURIComponent(slug)}`) })
export const useToday = (date?: string) =>
  useQuery({
    queryKey: ['today', date ?? 'as-of'],
    queryFn: () => get<DailyPlan>(`/api/today${date ? `?date=${encodeURIComponent(date)}` : ''}`),
  })
export const useExpansion = () => useQuery({ queryKey: ['expansion'], queryFn: () => get<ExpansionView>('/api/growth/expansion') })
export const useAdvocates = () =>
  useQuery({ queryKey: ['advocates'], queryFn: () => get<{ rows: (Advocacy & { slug: string })[] }>('/api/growth/advocates').then((r) => r.rows) })
export const fetchSource = (ref: string, account?: string) =>
  get<SourceRecord>(`/api/sources/${encodeURIComponent(ref)}${account ? `?account=${encodeURIComponent(account)}` : ''}`)
