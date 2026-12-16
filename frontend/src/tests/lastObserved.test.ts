import { describe, it, expect } from 'vitest'
import {
  lastObservedAt,
  daysSince,
  staleLevel,
  staleSortValue,
  daysSinceLabel,
} from '../utils/lastObserved'

const obs = (observedAt: string | null, extra: Record<string, any> = {}) =>
  ({
    observedAt,
    createdAt: '2026-01-01T10:00:00Z',
    createdById: 'teacher-1',
    studentId: 'student-1',
    ...extra,
  }) as any

describe('lastObservedAt', () => {
  it('returns null without observations', () => {
    expect(lastObservedAt([])).toBeNull()
    expect(lastObservedAt(undefined)).toBeNull()
  })

  it('picks the newest observation regardless of order', () => {
    const result = lastObservedAt([
      obs('2026-03-01T10:00:00Z'),
      obs('2026-05-01T10:00:00Z'),
      obs('2026-04-01T10:00:00Z'),
    ])
    expect(result?.toISOString()).toBe('2026-05-01T10:00:00.000Z')
  })

  it('falls back to createdAt when observedAt is missing', () => {
    expect(lastObservedAt([obs(null)])?.toISOString()).toBe('2026-01-01T10:00:00.000Z')
  })

  it('ignores observations a student wrote about themselves', () => {
    const own = obs('2026-06-01T10:00:00Z', { createdById: 'student-1' })
    expect(lastObservedAt([obs('2026-02-01T10:00:00Z'), own])?.toISOString()).toBe(
      '2026-02-01T10:00:00.000Z'
    )
  })
})

describe('daysSince', () => {
  const now = new Date(2026, 11, 15, 20, 0)
  it('counts calendar days', () => {
    expect(daysSince(new Date(2026, 11, 14, 8, 0), now)).toBe(1)
    expect(daysSince(new Date(2026, 11, 15, 1, 0), now)).toBe(0)
    expect(daysSince(new Date(2026, 10, 15, 12, 0), now)).toBe(30)
  })
  it('is null without a date', () => expect(daysSince(null, now)).toBeNull())
})

describe('staleLevel and sorting', () => {
  it('flags by limit', () => {
    expect(staleLevel(null, 14)).toBe('never')
    expect(staleLevel(3, 14)).toBe('ok')
    expect(staleLevel(7, 14)).toBe('warning')
    expect(staleLevel(14, 14)).toBe('stale')
  })
  it('ranks never observed as longest ago', () => {
    expect(staleSortValue(null)).toBeGreaterThan(staleSortValue(500))
  })
  it('labels', () => {
    expect(daysSinceLabel(null)).toBe('Aldri observert')
    expect(daysSinceLabel(0)).toBe('I dag')
    expect(daysSinceLabel(1)).toBe('1 dag siden')
    expect(daysSinceLabel(12)).toBe('12 dager siden')
  })
})
