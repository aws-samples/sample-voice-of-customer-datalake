import type { ReactNode } from 'react'
import { describe, expect, it } from 'vitest'
import { act, renderHook } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { useUrlDateRange } from './useUrlDateRange'
import type { DateRangeParams } from '../../api/client'

const DAY_MS = 86_400_000
const HEADER: DateRangeParams = { days: 30, date_basis: 'review' }

function daysAgo(days: number): string {
  return new Date(Date.now() - days * DAY_MS).toISOString().slice(0, 10)
}

function wrapperAt(entry: string) {
  return function Wrapper({ children }: Readonly<{ children: ReactNode }>) {
    return <MemoryRouter initialEntries={[entry]}>{children}</MemoryRouter>
  }
}

describe('useUrlDateRange (8.00.00)', () => {
  it("keeps the header's window without a range", () => {
    const { result } = renderHook(() => useUrlDateRange(HEADER), { wrapper: wrapperAt('/categories?category=billing') })
    expect(result.current.range).toBeNull()
    expect(result.current.dateParams).toStrictEqual(HEADER)
  })

  it("sends the URL's range as a window ending on its last day, on the import date", () => {
    const from = daysAgo(10)
    const to = daysAgo(4)
    const { result } = renderHook(() => useUrlDateRange(HEADER),
      { wrapper: wrapperAt(`/categories?from=${from}&to=${to}`) })
    expect(result.current.range).toStrictEqual({ from, to })
    expect(result.current.dateParams).toStrictEqual({ days: 7, until: to })
  })

  it("goes back to the header's window once cleared", () => {
    const { result } = renderHook(() => useUrlDateRange(HEADER),
      { wrapper: wrapperAt(`/categories?from=${daysAgo(3)}&to=${daysAgo(1)}`) })
    act(() => { result.current.clearRange() })
    expect(result.current.range).toBeNull()
    expect(result.current.dateParams).toStrictEqual(HEADER)
  })
})
