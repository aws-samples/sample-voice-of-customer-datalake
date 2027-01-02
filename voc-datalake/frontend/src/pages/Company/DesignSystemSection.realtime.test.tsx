/**
 * @fileoverview /company → Design system while a reference is read (8.00.00, docs/realtime.md): the section re-reads
 * at once on the read's `design_reference` job notice (lambda/shared/design_references.py `notify_reference_read`),
 * and its poll stays as the fallback, slowed to 10 s while push is live.
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import { act, screen, waitFor } from '@testing-library/react'
import { designCalls, registerDesignSectionHooks, renderDesignSection } from '@test/designSectionHarness'
import { deliverNotice, setRealtimeLive } from '../../realtime/hub'
import { DESIGN_REFERENCE_JOB_TYPE } from './DesignSystemSection'

vi.mock('../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))
vi.mock('../../store/authStore', async (importOriginal) =>
  (await import('@test/fetchApiRoutes')).authStoreWithOriginal(importOriginal))

const SITE = { id: 'ref_site', kind: 'website', title: 'Kiro Mail', url: 'https://www.kiromail.dev' }
const design = (status: string) => ({
  tokens: { colors: [], typography: [], spacing: [], radius: [] }, guidelines: '', references: [{ ...SITE, status }],
  integrations: { figma: false, github: false },
})
const reads = () => designCalls('GET /settings/design-system').length

registerDesignSectionHooks()
afterEach(() => {
  vi.useRealTimers()
  setRealtimeLive(false)
})

describe('a reference being read, with push live', () => {
  it('is read again at once on its notice, and not within the 5 s poll', async () => {
    setRealtimeLive(true)
    vi.useFakeTimers({ shouldAdvanceTime: true })
    const answers = [design('pending')]
    renderDesignSection({ 'GET /settings/design-system': () => answers.at(-1) })
    expect(await screen.findByText('Kiro Mail')).toBeInTheDocument()
    await act(async () => { await vi.advanceTimersByTimeAsync(5_000) })
    expect(reads()).toBe(1)
    answers.push(design('ready'))
    act(() => { deliverNotice({ type: 'job', job_id: SITE.id, job_type: DESIGN_REFERENCE_JOB_TYPE, status: 'ready' }) })
    await waitFor(() => { expect(reads()).toBe(2) })
  })

  it('ignores another kind of job notice', async () => {
    setRealtimeLive(true)
    renderDesignSection({ 'GET /settings/design-system': () => design('pending') })
    expect(await screen.findByText('Kiro Mail')).toBeInTheDocument()
    act(() => { deliverNotice({ type: 'job', job_id: 'j1', job_type: 'erasure', status: 'completed' }) })
    expect(reads()).toBe(1)
    expect(DESIGN_REFERENCE_JOB_TYPE).toBe('design_reference')
  })
})
