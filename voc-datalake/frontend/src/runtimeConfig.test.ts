/**
 * Tests for the runtime-config env fallback.
 *
 * Regression guard: when config.json is unavailable and the env config fails
 * schema validation (Cognito vars are usually absent in local development),
 * the fallback must keep a valid VITE_API_ENDPOINT instead of discarding it,
 * and otherwise point at the documented local mock port (3001), not the
 * previously hardcoded 3000 that nothing serves.
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'

/**
 * A fresh `./runtimeConfig` module per test (it holds the loaded config in a
 * module-level singleton), with the fallback paths' expected console noise
 * silenced and every env/global stub undone afterwards.
 */
function useFreshRuntimeConfigModule(): void {
  beforeEach(() => {
    vi.resetModules()
    vi.spyOn(console, 'warn').mockImplementation(() => {})
    vi.spyOn(console, 'error').mockImplementation(() => {})
  })

  afterEach(() => {
    vi.unstubAllEnvs()
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })
}

/** The cognito block a current deployment writes (and the env fallback builds). */
const COGNITO = { userPoolId: 'us-east-1_pool', clientId: 'client123', region: 'us-east-1' }

/** `fetch('/config.json')` answers `config`. */
function serveConfigJson(config: Record<string, unknown>): void {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: () => Promise.resolve(config) }))
}

/** `fetch('/config.json')` fails, so the env fallback runs. */
function noConfigJson(): void {
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('config.json unavailable')))
}

/** Load the config through a fresh module (see useFreshRuntimeConfigModule). */
async function loadFreshConfig() {
  const { loadRuntimeConfig } = await import('./runtimeConfig')
  return loadRuntimeConfig()
}

describe('loadRuntimeConfig: config.json and the env fallback', () => {
  useFreshRuntimeConfigModule()

  it.each([
    ['keeps a valid VITE_API_ENDPOINT when cognito vars are missing', 'http://localhost:9999', 'http://localhost:9999'],
    ['falls back to the documented mock port when no endpoint is configured', '', 'http://localhost:3001'],
    ['falls back to the documented mock port for a malformed endpoint', 'not-a-url', 'http://localhost:3001'],
  ])('%s', async (_title, envEndpoint, expected) => {
    vi.stubEnv('VITE_API_ENDPOINT', envEndpoint)
    noConfigJson()

    const config = await loadFreshConfig()

    expect(config.apiEndpoint).toBe(expected)
  })

  it('prefers a valid config.json over env vars', async () => {
    vi.stubEnv('VITE_API_ENDPOINT', 'http://localhost:9999')
    serveConfigJson({ apiEndpoint: 'https://real-api.example.com', cognito: COGNITO })

    const config = await loadFreshConfig()

    expect(config.apiEndpoint).toBe('https://real-api.example.com')
  })

  it('loads a config.json from a deployment that still writes identityPoolId (the key is ignored)', async () => {
    serveConfigJson({ apiEndpoint: 'https://real-api.example.com', cognito: { ...COGNITO, identityPoolId: 'us-east-1:old' } })

    const config = await loadFreshConfig()

    expect(config.cognito).toStrictEqual(COGNITO)
  })

  it('accepts the env config without VITE_IDENTITY_POOL_ID', async () => {
    vi.stubEnv('VITE_API_ENDPOINT', 'http://localhost:9999')
    vi.stubEnv('VITE_COGNITO_USER_POOL_ID', COGNITO.userPoolId)
    vi.stubEnv('VITE_COGNITO_CLIENT_ID', COGNITO.clientId)
    noConfigJson()

    const config = await loadFreshConfig()

    expect(config.cognito).toStrictEqual(COGNITO)
  })
})


describe('isWebSearchAvailable', () => {
  useFreshRuntimeConfigModule()

  const baseConfig = {
    apiEndpoint: 'https://real-api.example.com',
    cognito: {
      userPoolId: 'us-east-1_pool',
      clientId: 'client123',
      region: 'us-east-1',
    },
  }

  function stubConfigJson(config: Record<string, unknown>) {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
      ok: true,
      json: () => Promise.resolve(config),
    }))
  }

  it('is false before the config loads', async () => {
    const { isWebSearchAvailable } = await import('./runtimeConfig')
    expect(isWebSearchAvailable()).toBe(false)
  })

  it('is true when the deployment reports the feature', async () => {
    stubConfigJson({ ...baseConfig, features: { webSearch: true } })

    const { loadRuntimeConfig, isWebSearchAvailable } = await import('./runtimeConfig')
    await loadRuntimeConfig()

    expect(isWebSearchAvailable()).toBe(true)
  })

  it('is false when the deployment reports webSearch: false', async () => {
    stubConfigJson({ ...baseConfig, features: { webSearch: false } })

    const { loadRuntimeConfig, isWebSearchAvailable } = await import('./runtimeConfig')
    await loadRuntimeConfig()

    expect(isWebSearchAvailable()).toBe(false)
  })

  it('is false for older config.json files without a features block', async () => {
    stubConfigJson(baseConfig)

    const { loadRuntimeConfig, isWebSearchAvailable } = await import('./runtimeConfig')
    await loadRuntimeConfig()

    expect(isWebSearchAvailable()).toBe(false)
  })

  it('honors VITE_ENABLE_WEB_SEARCH in the env fallback for local development', async () => {
    vi.stubEnv('VITE_API_ENDPOINT', 'http://localhost:9999')
    vi.stubEnv('VITE_COGNITO_USER_POOL_ID', 'us-east-1_pool')
    vi.stubEnv('VITE_COGNITO_CLIENT_ID', 'client123')
    vi.stubEnv('VITE_ENABLE_WEB_SEARCH', 'true')
    noConfigJson()
    await loadFreshConfig()

    const { isWebSearchAvailable } = await import('./runtimeConfig')
    expect(isWebSearchAvailable()).toBe(true)
  })

  it('keeps the flag on the mock-only path (no Cognito vars at all)', async () => {
    // Regression: the invalid-env fallback (the branch that ALWAYS runs in
    // mock-only dev) rebuilt the config without the features block, so the
    // escape hatch never worked in the very environment it exists for.
    vi.stubEnv('VITE_ENABLE_WEB_SEARCH', 'true')
    noConfigJson()
    const config = await loadFreshConfig()

    const { isWebSearchAvailable } = await import('./runtimeConfig')
    expect(config.apiEndpoint).toBe('http://localhost:3001')
    expect(isWebSearchAvailable()).toBe(true)
  })

  it.each([
    ['engineering', 'isEngineeringAvailable', 'VITE_ENABLE_ENGINEERING'],
    ['workspaceDelete', 'isWorkspaceDeleteAvailable', 'VITE_ENABLE_WORKSPACE_DELETE'],
    ['voice', 'isVoiceAvailable', 'VITE_ENABLE_VOICE'],
    ['projectsPerWorkspace', 'isProjectsPerWorkspace', 'VITE_PROJECTS_PER_WORKSPACE'],
  ] as const)('reads features.%s only as true (%s), and %s on the mock-only path', async (flag, reader, envName) => {
    const answers = []
    for (const features of [{ [flag]: true }, { [flag]: false }, undefined]) {
      vi.resetModules()
      stubConfigJson(features === undefined ? baseConfig : { ...baseConfig, features })
      const module = await import('./runtimeConfig')
      answers.push(module[reader]())   // (before the config loads)
      await module.loadRuntimeConfig()
      answers.push(module[reader]())
    }
    expect(answers).toStrictEqual([false, true, false, false, false, false])
    vi.resetModules()
    vi.stubEnv(envName, 'true')
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('config.json unavailable')))
    const module = await import('./runtimeConfig')
    await module.loadRuntimeConfig()
    expect(module[reader]()).toBe(true)
  })

  it('reads features.bedrockWebSearch as offered unless false (an older config.json offers it, as before)', async () => {
    const answers = []
    for (const features of [{ bedrockWebSearch: true }, { bedrockWebSearch: false }, undefined]) {
      vi.resetModules()
      stubConfigJson(features === undefined ? baseConfig : { ...baseConfig, features })
      const module = await import('./runtimeConfig')
      await module.loadRuntimeConfig()
      answers.push(module.isBedrockWebSearchOffered())
    }
    expect(answers).toStrictEqual([true, false, true])
    vi.resetModules()
    vi.stubEnv('VITE_BEDROCK_WEB_SEARCH', 'false')
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('config.json unavailable')))
    const module = await import('./runtimeConfig')
    await module.loadRuntimeConfig()
    expect(module.isBedrockWebSearchOffered()).toBe(false)
  })
})

describe('board pool and email capability', () => {
  useFreshRuntimeConfigModule()

  const baseConfig = {
    apiEndpoint: 'https://real-api.example.com',
    cognito: { userPoolId: 'us-east-1_pool', clientId: 'client123', region: 'eu-west-1' },
  }
  const stubConfigJson = (config: Record<string, unknown>) => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: () => Promise.resolve(config) }))
  }

  it('reports no board before the config loads', async () => {
    const { getBoardPoolConfig } = await import('./runtimeConfig')
    expect(getBoardPoolConfig()).toBeNull()
  })

  it('exposes the board pool with the deployment region when config.json carries it', async () => {
    stubConfigJson({ ...baseConfig, board: { userPoolId: 'eu-west-1_board', clientId: 'boardclient' }, features: { email: true } })

    const { loadRuntimeConfig, getBoardPoolConfig } = await import('./runtimeConfig')
    const config = await loadRuntimeConfig()

    expect(getBoardPoolConfig()).toStrictEqual({ userPoolId: 'eu-west-1_board', clientId: 'boardclient', region: 'eu-west-1', signIn: 'email_otp', selfSignUp: true })
    expect(config.features?.email).toBe(true)
  })

  it('carries the Cognito-email sign-in mode of a pool without SES', async () => {
    stubConfigJson({ ...baseConfig, board: { userPoolId: 'eu-west-1_board', clientId: 'boardclient', signIn: 'code' } })

    const { loadRuntimeConfig, getBoardPoolConfig } = await import('./runtimeConfig')
    await loadRuntimeConfig()

    expect(getBoardPoolConfig()?.signIn).toBe('code')
  })

  it.each([
    [false, false], [true, true], ['yes', false],
  ])('reads board.selfSignUp %j as %j (anything but a boolean is the closed pool)', async (given, read) => {
    stubConfigJson({ ...baseConfig, board: { userPoolId: 'eu-west-1_board', clientId: 'boardclient', selfSignUp: given } })

    const { loadRuntimeConfig, getBoardPoolConfig } = await import('./runtimeConfig')
    await loadRuntimeConfig()

    expect(getBoardPoolConfig()?.selfSignUp).toBe(read)
  })

  it('reads an unknown sign-in mode as EMAIL_OTP rather than dropping the pool', async () => {
    stubConfigJson({ ...baseConfig, board: { userPoolId: 'eu-west-1_board', clientId: 'boardclient', signIn: 'magic' } })

    const { loadRuntimeConfig, getBoardPoolConfig } = await import('./runtimeConfig')
    await loadRuntimeConfig()

    expect(getBoardPoolConfig()).toMatchObject({ userPoolId: 'eu-west-1_board', signIn: 'email_otp' })
  })

  it('reads a deployment without the board pool as no board, keeping the rest of the config', async () => {
    stubConfigJson(baseConfig)

    const { loadRuntimeConfig, getBoardPoolConfig } = await import('./runtimeConfig')
    const config = await loadRuntimeConfig()

    expect(config.apiEndpoint).toBe('https://real-api.example.com')
    expect(getBoardPoolConfig()).toBeNull()
    expect(config.features?.email).toBeUndefined()
  })

  it('treats a malformed board block as no board instead of discarding config.json', async () => {
    stubConfigJson({ ...baseConfig, board: { userPoolId: '', clientId: 7 } })

    const { loadRuntimeConfig, getBoardPoolConfig } = await import('./runtimeConfig')
    const config = await loadRuntimeConfig()

    expect(config.cognito.userPoolId).toBe('us-east-1_pool')
    expect(getBoardPoolConfig()).toBeNull()
  })
})

describe('the Cognito hosted UI (MCP OAuth consent redirects)', () => {
  useFreshRuntimeConfigModule()

  const cognito = { userPoolId: 'us-east-1_pool', clientId: 'client123', region: 'us-east-1', identityPoolId: 'us-east-1:identity' }
  const load = async (hostedUiDomain: unknown) => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
      ok: true, json: () => Promise.resolve({ apiEndpoint: 'https://real-api.example.com', cognito: { ...cognito, hostedUiDomain } }),
    }))
    const module = await import('./runtimeConfig')
    const config = await module.loadRuntimeConfig()
    return { origin: module.getHostedUiOrigin(), config }
  }

  it('is null before the config loads', async () => {
    const { getHostedUiOrigin } = await import('./runtimeConfig')
    expect(getHostedUiOrigin()).toBeNull()
  })

  it('answers the https origin of the configured host', async () => {
    const { origin } = await load('voc-example.auth.us-east-1.amazoncognito.com')
    expect(origin).toBe('https://voc-example.auth.us-east-1.amazoncognito.com')
  })

  // Refused, not normalised: a bare domain prefix (no dots), a scheme, a trailing slash or a path.
  it.each([undefined, '', 'voc-example', 'https://voc.auth.us-east-1.amazoncognito.com', 'voc.auth.us-east-1.amazoncognito.com/', 'evil.example.com/path', 7])(
    'reads %s as no hosted UI, keeping the rest of config.json',
    async (value) => {
      const { origin, config } = await load(value)
      expect(origin).toBeNull()
      expect(config.cognito.userPoolId).toBe('us-east-1_pool')
    },
  )
})
