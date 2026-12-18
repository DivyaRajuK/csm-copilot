const STEPS = [1, 2, 2.5, 5, 10]

/** Axis ticks from 0 that cover `max` in at most five round steps (1, 2, 2.5 or 5 times a power of ten). */
export function niceTicks(max: number): number[] {
  if (max <= 0) return [0, 1]
  const mag = 10 ** Math.floor(Math.log10(max / 5))
  const step = STEPS.map((s) => s * mag).find((s) => Math.ceil(max / s) <= 5) ?? mag * 10
  const n = Math.ceil(max / step)
  return Array.from({ length: n + 1 }, (_, i) => i * step)
}
