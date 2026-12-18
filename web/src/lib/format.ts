/** Same rule as the CLI's money(): $186K below a million, $1.53M above. */
export function money(x: number): string {
  if (x < 1_000_000) return `$${Math.round(x / 1000).toLocaleString('en-US')}K`
  return `$${(x / 1_000_000).toFixed(2)}M`
}

export function pct(x: number): string {
  return `${Math.round(x * 100)}%`
}

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

/** "2026-12-09" -> "Dec 9, 2026". Parsed by hand so no time zone can shift the day. */
export function shortDate(iso: string): string {
  const [y, m, d] = iso.slice(0, 10).split('-').map(Number)
  return `${MONTHS[m - 1]} ${d}, ${y}`
}

/** "2026-12-09" -> "Dec 9". */
export function monthDay(iso: string): string {
  const [, m, d] = iso.slice(0, 10).split('-').map(Number)
  return `${MONTHS[m - 1]} ${d}`
}

/** "2026-12-08" -> "Tuesday, Dec 8". */
export function weekdayDate(iso: string): string {
  const [y, m, d] = iso.slice(0, 10).split('-').map(Number)
  const weekday = new Date(Date.UTC(y, m - 1, d)).toLocaleDateString('en-US', { weekday: 'long', timeZone: 'UTC' })
  return `${weekday}, ${MONTHS[m - 1]} ${d}`
}

export function usd(x: number): string {
  return `$${Math.round(x).toLocaleString('en-US')}`
}

const FULL_MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']

/** "2026-11" -> "Nov '26" (axis) or "November 2026" (full). */
export function monthLabel(ym: string, full = false): string {
  const [y, m] = ym.split('-').map(Number)
  return full ? `${FULL_MONTHS[m - 1]} ${y}` : `${MONTHS[m - 1]} '${String(y).slice(2)}`
}
