/**
 * The source settings' wire (7.122.00): the profiles with the scope's default PII policy, read for its editors, the
 * new-profile default (the server's rule) and the policy a source's items get.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('./client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))
import { fetchApi, resetFetchApi, routeFetchApi, sentFetchApiBody } from '@test/fetchApiRoutes'
import {
  defaultSourceProfile, newProfilePii, normalizeSourceSettings, sourceProfilesApi,
} from './sourceProfilesApi'

const form = { ...defaultSourceProfile('feedback_form', 'Feedback forms', 'allow') }

describe('normalizeSourceSettings', () => {
  it("keeps the row's version its editors read (8.00.00), to send back as base_etag", () => {
    expect(normalizeSourceSettings({ sources: [], default_pii: 'redact', default_pii_saved: true, etag: 'abc123' }))
      .toStrictEqual({ sources: [], defaultPii: 'redact', defaultPiiSaved: true, formsPii: null, etag: 'abc123' })
    expect(normalizeSourceSettings({ sources: [], etag: 'x'.repeat(65) })).not.toHaveProperty('etag')
  })

  it("reads an editor's answer: the profiles, the default and whether it was saved", () => {
    expect(normalizeSourceSettings({ sources: [form], default_pii: 'redact', default_pii_saved: true, feedback_form_pii: 'allow' }))
      .toStrictEqual({ sources: [form], defaultPii: 'redact', defaultPiiSaved: true, formsPii: 'allow' })
  })

  it('reads a legacy default as not saved', () => {
    expect(normalizeSourceSettings({ sources: [], default_pii: 'allow', default_pii_saved: false }))
      .toStrictEqual({ sources: [], defaultPii: 'allow', defaultPiiSaved: false, formsPii: null })
  })

  it("reads everyone else's restricted list as no default, never saved, with the forms policy", () => {
    expect(normalizeSourceSettings({ sources: [{ id: 'feedback_form', label: 'Feedback forms', restricted: false }], feedback_form_pii: 'summary_only' }))
      .toMatchObject({ defaultPii: null, defaultPiiSaved: false, formsPii: 'summary_only' })
  })

  it('reads a forms policy outside the three as none', () => {
    expect(normalizeSourceSettings({ sources: [], feedback_form_pii: 'maybe' })).toMatchObject({ formsPii: null })
  })

  it('reads a policy outside the three as none, and a saved flag without a policy as not saved', () => {
    expect(normalizeSourceSettings({ sources: [], default_pii: 'maybe', default_pii_saved: true }))
      .toStrictEqual({ sources: [], defaultPii: null, defaultPiiSaved: false, formsPii: null })
  })

  it('reads junk as no settings', () => {
    expect(normalizeSourceSettings('nope')).toStrictEqual({ sources: [], defaultPii: null, defaultPiiSaved: false, formsPii: null })
  })
})

describe('newProfilePii', () => {
  it('starts a new profile at the saved default', () => {
    expect(newProfilePii({ defaultPii: 'summary_only', defaultPiiSaved: true })).toBe('summary_only')
    expect(newProfilePii({ defaultPii: 'allow', defaultPiiSaved: true })).toBe('allow')
  })

  it('starts it at redact while no default is saved, whatever the legacy default', () => {
    expect(newProfilePii({ defaultPii: 'allow', defaultPiiSaved: false })).toBe('redact')
    expect(newProfilePii({ defaultPii: null, defaultPiiSaved: false })).toBe('redact')
  })
})

describe('the source settings calls', () => {
  beforeEach(() => {
    resetFetchApi()
    routeFetchApi({
      'GET /settings/sources': () => ({ sources: [form], default_pii: 'allow', default_pii_saved: false }),
      'PUT /settings/sources': (body) => ({ success: true, sources: [form], default_pii: 'redact', default_pii_saved: true, sent: body }),
    })
  })

  it("reads the deployment's settings without the workspace header", async () => {
    await expect(sourceProfilesApi.getSourceSettings('deployment'))
      .resolves.toStrictEqual({ sources: [form], defaultPii: 'allow', defaultPiiSaved: false, formsPii: null })
    expect(fetchApi).toHaveBeenCalledWith('/settings/sources', { method: 'GET' }, 'deployment')
  })

  it('saves the default beside the profiles and reads the answer', async () => {
    await expect(sourceProfilesApi.saveSourceSettings({ sources: [form], default_pii: 'redact' }, 'deployment'))
      .resolves.toStrictEqual({ sources: [form], defaultPii: 'redact', defaultPiiSaved: true, formsPii: null })
    expect(sentFetchApiBody('/settings/sources', 'PUT')).toStrictEqual({ sources: [form], default_pii: 'redact' })
  })

  it('sends no default when the page has none to save', async () => {
    await sourceProfilesApi.saveSourceSettings({ sources: [form] })
    expect(sentFetchApiBody('/settings/sources', 'PUT')).toStrictEqual({ sources: [form] })
  })
})
