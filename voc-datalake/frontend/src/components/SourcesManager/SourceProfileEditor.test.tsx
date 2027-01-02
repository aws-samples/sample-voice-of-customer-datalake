/**
 * One source profile's editor on its own: each field reports the whole profile with that one change (the PII policy,
 * restricted, the enrichment model's name and address pass under a redacting policy only, a dimension's default,
 * the tags), and the deployment's profile shows why there is no retention field while the windows cannot be read.
 */
import { describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { defaultSourceProfile } from '../../api/sourceProfilesApi'
import SourceProfileEditor from './SourceProfileEditor'
import type { Dimension } from '../../api/dimensionsSchema'
import type { SourceProfile } from '../../api/sourceProfilesApi'

const USER_TYPE: Dimension = {
  key: 'user_type', label: 'User type', infer: false,
  values: [{ name: 'customer', label: 'Customer' }, { name: 'partner', label: 'Partner' }],
}
const SUPPORT = defaultSourceProfile('support_tickets', 'Support tickets')

/** The editor of `profile` kept forever; answers the user and the change spy. */
function renderEditor(profile: SourceProfile = SUPPORT, extra: { windowsUnavailable?: boolean } = {}) {
  const onChange = vi.fn<(next: SourceProfile) => void>()
  render(
    <SourceProfileEditor profile={profile} keepForever retentionText="" dimensions={[USER_TYPE]} onChange={onChange}
      onRetentionChange={vi.fn()} onTagsValidityChange={vi.fn()} onRemove={vi.fn()} {...extra} />,
  )
  return { user: userEvent.setup(), onChange }
}

describe('SourceProfileEditor', () => {
  it('reports a new PII policy', async () => {
    const { user, onChange } = renderEditor()
    await user.selectOptions(screen.getByLabelText('Personal data'), 'summary_only')
    expect(onChange).toHaveBeenCalledExactlyOnceWith({ ...SUPPORT, pii: 'summary_only' })
  })

  it('reports the profile restricted', async () => {
    const { user, onChange } = renderEditor()
    await user.click(screen.getByRole('switch', { name: /Restricted/ }))
    expect(onChange).toHaveBeenCalledExactlyOnceWith({ ...SUPPORT, restricted: true })
  })

  it('turns the model pass on under a redacting policy', async () => {
    const { user, onChange } = renderEditor()
    await user.click(screen.getByRole('switch', { name: /Find names and addresses in other languages/ }))
    expect(onChange).toHaveBeenCalledExactlyOnceWith({ ...SUPPORT, pii_llm: true })
  })

  it('offers no model pass under Keep as received', () => {
    renderEditor({ ...SUPPORT, pii: 'allow' })
    expect(screen.queryByRole('switch', { name: /Find names and addresses in other languages/ })).toBeNull()
  })

  it('reports a dimension default and typed tags', async () => {
    const { user, onChange } = renderEditor()
    await user.selectOptions(screen.getByLabelText('User type'), 'partner')
    expect(onChange).toHaveBeenLastCalledWith({ ...SUPPORT, dimension_defaults: { user_type: 'partner' } })
    await user.type(screen.getByLabelText('Tags'), 'vip')
    expect(onChange).toHaveBeenLastCalledWith({ ...SUPPORT, tags: ['vip'] })
  })

  it('says why there is no retention field while the windows cannot be read', () => {
    renderEditor(SUPPORT, { windowsUnavailable: true })
    expect([
      screen.queryByRole('checkbox', { name: 'Keep reviews forever' }),
      screen.getByText(/^Retention: unavailable until the retention windows load/).tagName,
    ]).toStrictEqual([null, 'P'])
  })
})
