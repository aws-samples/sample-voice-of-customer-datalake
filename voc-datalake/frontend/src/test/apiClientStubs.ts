/**
 * @fileoverview A `vi.mock` factory for `api/client` that keeps the real module and replaces only some
 * `api` methods with a spec's doubles:
 *
 *   vi.mock('../../api/client', async (importOriginal) =>
 *     (await import('@test/apiClientStubs')).clientWithApiStubs(importOriginal, { getSentiment, getEntities }))
 *
 * (`vi.mock` is hoisted above static imports, so the helper is reached through a dynamic import.)
 */
type ClientModule = typeof import('../api/client')

/** The real `api/client`, with `stubs` laid over its `api` object. */
export async function clientWithApiStubs(importOriginal: <T>() => Promise<T>, stubs: Readonly<Record<string, unknown>>) {
  const actual = await importOriginal<ClientModule>()
  return { ...actual, api: { ...actual.api, ...stubs } }
}
