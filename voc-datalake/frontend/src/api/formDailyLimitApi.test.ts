/**
 * A form's daily response cap (8.00.00): the admins' write and the lenient read of the cap a form route answers.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('./client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

import { resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import { dailyLimitSchema, setFormDailyLimit } from './formDailyLimitApi'

const CAP = { limit: 25_000, default: 10_000, highest: 100_000, raised: true, set_by: 'sub-ad', set_at: '2026-12-26T10:00:00Z' }

beforeEach(() => resetFetchApi())

describe('dailyLimitSchema', () => {
  it('reads the cap as the server shows it, who and when included', () => {
    expect(dailyLimitSchema.parse(CAP)).toStrictEqual(CAP)
  })

  it('leaves out a stamp it cannot read, and refuses a cap that is no whole positive number', () => {
    expect(dailyLimitSchema.parse({ ...CAP, set_by: 7, set_at: undefined }))
      .toStrictEqual({ limit: 25_000, default: 10_000, highest: 100_000, raised: true })
    expect(dailyLimitSchema.safeParse({ ...CAP, limit: 2.5 }).success).toBe(false)
    expect(dailyLimitSchema.safeParse({ ...CAP, raised: 'yes' }).success).toBe(false)
  })
})

describe('setFormDailyLimit', () => {
  it('POSTs the cap to the form, and resolves to the cap the server holds', async () => {
    const handler = vi.fn((_body: unknown) => ({ success: true, form_id: 'f 1', daily_limit: CAP }))
    routeFetchApi({ 'POST /feedback-forms/f%201/daily-limit': handler })
    await expect(setFormDailyLimit('f 1', 25_000)).resolves.toStrictEqual(CAP)
    expect(handler).toHaveBeenCalledExactlyOnceWith({ daily_limit: 25_000 })
  })

  it('sends null to put it back to the default', async () => {
    const handler = vi.fn((_body: unknown) => ({ daily_limit: { ...CAP, limit: 10_000, raised: false } }))
    routeFetchApi({ 'POST /feedback-forms/f_1/daily-limit': handler })
    await expect(setFormDailyLimit('f_1', null)).resolves.toMatchObject({ limit: 10_000, raised: false })
    expect(handler).toHaveBeenCalledExactlyOnceWith({ daily_limit: null })
  })

  it('rejects an answer without a cap, and a refusal, like the client', async () => {
    routeFetchApi({ 'POST /feedback-forms/f_1/daily-limit': () => ({ success: true }) })
    await expect(setFormDailyLimit('f_1', 20_000)).rejects.toThrow(/daily_limit/)
    routeFetchApi({}, { missStatus: 403 })
    await expect(setFormDailyLimit('f_1', 20_000)).rejects.toThrow('API Error: 403')
  })
})
