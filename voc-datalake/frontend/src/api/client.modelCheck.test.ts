/**
 * @fileoverview The client reads the model check's parts of `GET /settings/model` by the API's names
 * (lambda/api/settings_handler.py `get_model_settings`): the legacy global pick's and the deployment's default's falls,
 * each offered row's `not_confirmed`, the rows the check fails and the check's summary. The page's specs mock the
 * client, so this is where a wrong name would show.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { installFetchMock, mockJsonOnce } from '@test/fetch-mock'

vi.mock('../store/configStore', () => import('@test/api-mocks').then((m) => m.configStoreMock('https://api.example.com')))

import { api } from './client'

const OPUS55 = 'global.anthropic.claude-opus-5-5'
const SONNET55 = 'global.anthropic.claude-sonnet-5-5'

beforeEach(() => {
  vi.clearAllMocks()
  installFetchMock()
})

describe('getModelSettings and the model check', () => {
  it('reads each part by the name the API sends', async () => {
    mockJsonOnce({
      available_models: [{ key: 'sonnet55', id: SONNET55, label: 'Claude Sonnet 5.5', description: '', not_confirmed: true }],
      unavailable_models: [{ key: 'opus55', id: OPUS55, label: 'Claude Opus 5.5', description: '' }],
      surfaces: [],
      model_id: OPUS55,
      deployment_default: OPUS55,
      model_id_fallback: { from: OPUS55, to: SONNET55, why: 'No access.' },
      deployment_default_fallback: { from: OPUS55, to: null },
      model_check: { read: true, enforced: true, this_release: true, checked_at: 1, expired: false, under_way: true },
    })
    const settings = await api.getModelSettings()
    expect([settings.model_id_fallback, settings.deployment_default_fallback, settings.available_models[0]?.not_confirmed,
      settings.unavailable_models.map((model) => model.id), settings.model_check?.under_way]).toStrictEqual([
      { from: OPUS55, to: SONNET55, why: 'No access.' }, { from: OPUS55, to: null }, true, [OPUS55], true])
  })

  it('reads a surface\'s built-in default apart from what Automatic runs, an older answer\'s as not known', async () => {
    mockJsonOnce({ available_models: [], model_id: OPUS55, surfaces: [
      { key: 'enrichment', default_id: OPUS55, selected: null, built_in_default: SONNET55 },
      { key: 'chat', default_id: SONNET55, selected: null }] })
    const settings = await api.getModelSettings()
    expect(settings.surfaces.map((surface) => [surface.default_id, surface.built_in_default])).toStrictEqual([
      [OPUS55, SONNET55], [SONNET55, '']])
  })

  it('reads an answer without its surfaces list as no surfaces (frontend-01)', async () => {
    mockJsonOnce({ available_models: [], model_id: null })
    const settings = await api.getModelSettings()
    expect(settings.surfaces).toStrictEqual([])
  })

  it('reads an older answer as nothing to say', async () => {
    mockJsonOnce({ available_models: [], surfaces: [], model_id: null })
    const settings = await api.getModelSettings()
    expect([settings.model_id_fallback, settings.deployment_default_fallback, settings.unavailable_models,
      settings.model_check]).toStrictEqual([null, null, [], null])
  })
})
