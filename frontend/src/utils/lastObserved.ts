import type { ObservationType } from '../generated/types.gen'

const DAY_MS = 24 * 60 * 60 * 1000

export type StaleLevel = 'never' | 'ok' | 'warning' | 'stale'

type ObservationDates = Pick<
  ObservationType,
  'observedAt' | 'createdAt' | 'createdById' | 'studentId'
>

// The date an observation is about. observedAt is nullable in the model, so fall back to createdAt.
const observationTime = (observation: ObservationDates): number | null => {
  const value = observation.observedAt || observation.createdAt
  const time = value ? new Date(value).getTime() : NaN
  return Number.isNaN(time) ? null : time
}

// Latest observation made by a teacher (observations a student has written about themselves are ignored).
// Only the newest one matters, so deleted or older observations do not change the result.
export const lastObservedAt = (
  observations: ObservationDates[] | undefined | null
): Date | null => {
  let latest: number | null = null
  for (const observation of observations || []) {
    if (observation.createdById && observation.createdById === observation.studentId) continue
    const time = observationTime(observation)
    if (time !== null && (latest === null || time > latest)) latest = time
  }
  return latest === null ? null : new Date(latest)
}

const startOfDay = (date: Date) =>
  new Date(date.getFullYear(), date.getMonth(), date.getDate()).getTime()

// Whole calendar days since the date, null when there is no date
export const daysSince = (date: Date | null, now: Date = new Date()): number | null =>
  date ? Math.round((startOfDay(now) - startOfDay(date)) / DAY_MS) : null

// Sort value where "never observed" ranks as longest ago
export const staleSortValue = (days: number | null): number => (days === null ? Infinity : days)

export const staleLevel = (days: number | null, limitDays: number): StaleLevel => {
  if (days === null) return 'never'
  if (days >= limitDays) return 'stale'
  if (days >= limitDays / 2) return 'warning'
  return 'ok'
}

// Punkt tag skin for a stale level
export const staleSkin = (days: number | null, limitDays: number): string => {
  const level = staleLevel(days, limitDays)
  return level === 'ok' ? 'green-light' : level === 'warning' ? 'yellow' : 'red-light'
}

export const daysSinceLabel = (days: number | null): string => {
  if (days === null) return 'Aldri observert'
  if (days === 0) return 'I dag'
  if (days === 1) return '1 dag siden'
  return `${days} dager siden`
}
