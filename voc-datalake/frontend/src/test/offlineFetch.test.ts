/**
 * setup.ts: a spec never reaches the network. An unstubbed request fails at once with the error fetch gives for a
 * host it cannot reach (no DNS lookup, so no wait that grows with the machine's load), and a spec's own stub still
 * replaces it.
 */
import { afterEach, describe, expect, it, vi } from 'vitest'

describe('fetch in the specs', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it.each<[kind: string, input: Parameters<typeof fetch>[0], url: string]>([
    ['a text', 'https://api.example.com/v1/settings/design-system', 'https://api.example.com/v1/settings/design-system'],
    ['a URL', new URL('https://api.test/settings/sources'), 'https://api.test/settings/sources'],
    ['a Request', new Request('https://api.example.com/v1/settings/categories'), 'https://api.example.com/v1/settings/categories'],
  ])('refuses %s at once, naming it, as an unreachable host', async (_kind, input, url) => {
    const refusal: unknown = await fetch(input).catch((error: unknown) => error)

    expect(refusal).toBeInstanceOf(TypeError)
    expect(refusal).toMatchObject({ message: 'fetch failed', cause: { message: `no network in tests: ${url}` } })
  })

  it('is replaced by a spec\'s own stub, and back after it', async () => {
    vi.stubGlobal('fetch', vi.fn(() => Promise.resolve(new Response('{}'))))
    expect((await fetch('https://api.example.com/v1/x')).ok).toBe(true)

    vi.unstubAllGlobals()

    await expect(fetch('https://api.example.com/v1/x')).rejects.toThrow('fetch failed')
  })
})
