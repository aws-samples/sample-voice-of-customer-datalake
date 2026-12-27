/**
 * Which menu items the deployment shows (`menuStatus` in cdk.context.json, generated into menu-config.json): an item
 * switched off is hidden, an item the config does not name is shown, and a config that is not a map of switches is
 * ignored with a warning, so every item shows.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

/** The module as it loads with `config` as its generated menu config. */
async function loadWith(config: Record<string, unknown>) {
  vi.doMock('./menu-config.json', () => ({ default: config }))
  return import('./menuConfig')
}

beforeEach(() => {
  vi.resetModules()
})

afterEach(() => {
  vi.doUnmock('./menu-config.json')
  vi.restoreAllMocks()
})

describe('isMenuItemEnabled', () => {
  it.each([
    ['an item switched off', 'radar', false],
    ['an item switched on', 'home', true],
    ['an item the config does not name', 'brand-new-page', true],
  ])('answers %s', async (_case, key, enabled) => {
    const { isMenuItemEnabled } = await loadWith({ home: true, radar: false })
    expect(isMenuItemEnabled(key)).toBe(enabled)
  })

  it('shows every item, with a warning, when the config is not a map of switches', async () => {
    const warn = vi.spyOn(console, 'warn').mockReturnValue(undefined)
    const { isMenuItemEnabled } = await loadWith({ radar: 'off' })
    expect(isMenuItemEnabled('radar')).toBe(true)
    expect(warn).toHaveBeenCalledWith('Invalid menu config, using empty config')
  })
})
