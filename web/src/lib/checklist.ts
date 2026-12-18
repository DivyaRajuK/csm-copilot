// Which Today tasks the visitor ticked off, per plan date, kept in this browser only.
const key = (date: string) => `csm-copilot:done:${date}`

export function loadDone(date: string): Set<string> {
  try {
    const raw = JSON.parse(localStorage.getItem(key(date)) ?? '[]')
    return new Set(Array.isArray(raw) ? raw.filter((x): x is string => typeof x === 'string') : [])
  } catch {
    return new Set()
  }
}

export function toggleDone(date: string, id: string): Set<string> {
  const done = loadDone(date)
  if (done.has(id)) done.delete(id)
  else done.add(id)
  try {
    localStorage.setItem(key(date), JSON.stringify([...done]))
  } catch {
    /* storage full or blocked: the tick just isn't remembered */
  }
  return done
}
