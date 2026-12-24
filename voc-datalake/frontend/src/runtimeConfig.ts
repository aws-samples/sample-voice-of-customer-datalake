/**
 * @fileoverview Runtime configuration loader.
 * 
 * Fetches configuration from /config.json at runtime, allowing the same
 * build artifact to work across multiple environments (dev, staging, prod).
 * 
 * The config.json is deployed by CDK with environment-specific values.
 * Falls back to VITE_* environment variables for local development.
 */

import { z } from 'zod'
import { getEnvString } from './lib/env'

// URL regex pattern for validation (replaces deprecated z.string().url())
const urlPattern = /^https?:\/\/.+/
// A bare DNS host (no scheme, port or path), as VocCoreStack's UserPoolDomain output writes it.
const HOSTED_UI_HOST = /^[a-z0-9-]+(?:\.[a-z0-9-]+)+$/

const BoardConfigSchema = z.object({
  userPoolId: z.string().min(1),
  clientId: z.string().min(1),
  /**
   * How the pool emails its sign-in codes (lib/stacks/core-board-auth.ts): `email_otp` (SES, with
   * `-c emailFrom`) or `code` (Cognito's own email: sign-up confirmation / password-reset codes).
   * Absent (a config written before 5.45.00, always an SES deployment) = `email_otp`.
   */
  signIn: z.enum(['email_otp', 'code']).catch('email_otp').default('email_otp'),
  /**
   * Whether a new person may create their own board account (`-c boardSelfSignUp=true`, 7.09.00,
   * lib/utils/board-self-sign-up.ts). False: the pool is admin-create only, so sign-in never calls SignUp and only an
   * account that already exists gets a code. Absent (a config written before 7.09.00, when self sign-up was always on)
   * = true; anything else = false, the safe reading.
   */
  selfSignUp: z.boolean().catch(false).default(true),
})

type BoardSignInMode = 'email_otp' | 'code'

/**
 * The AppSync Events API the SPA subscribes to for push notifications (docs/realtime.md): both hosts,
 * no scheme, as VocApiStack's RealtimeHttpDns / RealtimeDns outputs write them. Lenient: absent or
 * malformed (an older deployment, the dev mock) = no push, and every view polls exactly as before.
 */
const RealtimeConfigSchema = z.object({
  // A bare DNS host, the same shape as the hosted-UI host.
  httpDns: z.string().regex(HOSTED_UI_HOST),
  realtimeDns: z.string().regex(HOSTED_UI_HOST),
})

/** Where to connect for push notifications. */
export type RealtimeEndpoints = z.infer<typeof RealtimeConfigSchema>

/** The board pool's ids plus the region every pool of the deployment lives in. */
export interface BoardPoolConfig {
  readonly userPoolId: string
  readonly clientId: string
  readonly region: string
  readonly signIn?: BoardSignInMode
  readonly selfSignUp?: boolean
}

// Schema for runtime configuration
const RuntimeConfigSchema = z.object({
  apiEndpoint: z.string().regex(urlPattern, 'Invalid URL format'),
  cognito: z.object({
    userPoolId: z.string().min(1),
    clientId: z.string().min(1),
    region: z.string().min(1),
    /**
     * The user pool's hosted-UI host (`<prefix>.auth.<region>.amazoncognito.com`): the only origin besides
     * a loopback or the client's own callback the MCP OAuth consent page navigates to (api/oauthRedirect.ts).
     * Lenient: absent or malformed (an older config.json) = no hosted UI, so that redirect is refused.
     */
    hostedUiDomain: z.string().regex(HOSTED_UI_HOST).optional().catch(undefined),
  }),
  // Optional capability flags: deployments without a given capability omit
  // the flag (or the whole block) and the UI hides the feature.
  features: z.object({
    webSearch: z.boolean().optional(),
    /** Participant email sending is configured (`-c emailFrom`); the UI explains it is off otherwise. */
    email: z.boolean().optional(),
    /** The app user pool allows passkey sign-in (5.65); older deployments omit it and the UI offers none. */
    passkey: z.boolean().optional(),
    /** The engineering agents module is deployed (the default; off with -c engineeringAgents=false); otherwise no
     *  "New engineering flow". */
    engineering: z.boolean().optional(),
    /** A workspace's admins may delete it (the default; off with -c workspaceHardDelete=false); otherwise Workspace
     *  settings offers no delete. */
    workspaceDelete: z.boolean().optional(),
    /** Talk to the personas by voice (7.69.00; the default in the voice Regions, off with -c voicePersonas=false);
     *  otherwise no Talk on a persona. */
    voice: z.boolean().optional(),
    /**
     * Projects are per workspace (-c workspacesNative=true: the Lambdas' `PROJECTS_RESOLVE`, docs/multi-workspace.md
     * "3h, the switch"), so a workspace's pages offer its own projects and none outside a workspace; otherwise, as
     * before the switch, projects are the deployment's and are offered outside a workspace only.
     */
    projectsPerWorkspace: z.boolean().optional(),
    /**
     * Review pages may be read with Amazon Bedrock web search (`bedrock_web_search`): false where the deployment
     * offers no web search models (under `-c inferenceScope=eu` the requests would leave the EU, and the API refuses
     * the method), so the Data sources page hides it. Absent (an older config.json) = offered, as before.
     */
    bedrockWebSearch: z.boolean().optional(),
  }).optional(),
  /**
   * The feature-request board's own Cognito user pool (docs/feature-requests.md), present only when
   * the deployment created it. Lenient: a malformed block reads as "no board" rather than throwing
   * away the whole config (which would blank the app's own sign-in).
   */
  board: BoardConfigSchema.optional().catch(undefined),
  /** Push notifications (docs/realtime.md); absent = polling only. */
  realtime: RealtimeConfigSchema.optional().catch(undefined),
})

export type RuntimeConfig = z.infer<typeof RuntimeConfigSchema>

// Singleton state using a mutable container (const reference, mutable contents)
const configState: { config: RuntimeConfig | null; promise: Promise<RuntimeConfig> | null } = {
  config: null,
  promise: null,
}

/**
 * Fetches runtime configuration from /config.json.
 * Returns cached config if already loaded.
 * Falls back to environment variables if fetch fails.
 */
export async function loadRuntimeConfig(): Promise<RuntimeConfig> {
  // Return cached config if available
  if (configState.config) {
    return configState.config
  }

  // Return existing promise if loading is in progress
  if (configState.promise) {
    return configState.promise
  }

  configState.promise = fetchConfig()
  configState.config = await configState.promise
  return configState.config
}

/**
 * Gets the runtime config synchronously.
 * Throws if config hasn't been loaded yet.
 */
export function getRuntimeConfig(): RuntimeConfig {
  if (!configState.config) {
    throw new Error('Runtime config not loaded. Call loadRuntimeConfig() first.')
  }
  return configState.config
}

/**
 * Checks if runtime config has been loaded.
 */
export function isConfigLoaded(): boolean {
  return configState.config !== null
}

/**
 * Whether this deployment has the AgentCore web search gateway, i.e. the
 * chat/research "search the web" options should be offered at all.
 * Safe to call before config load (returns false).
 */
export function isWebSearchAvailable(): boolean {
  return configState.config?.features?.webSearch === true
}

/**
 * Whether this deployment has the engineering agents module (`features.engineering`), so the workflow library
 * offers a new engineering flow. Engineering flows already saved are still listed and opened either way.
 * Safe to call before config load (returns false).
 */
export function isEngineeringAvailable(): boolean {
  return configState.config?.features?.engineering === true
}

/**
 * Whether this deployment lets a workspace's admins delete it (`features.workspaceDelete`: on by default, off with
 * `-c workspaceHardDelete=false`), so Workspace settings offers "Delete workspace". The server refuses the delete
 * (403) without the hard delete either way. Safe to call before config load (returns false).
 */
export function isWorkspaceDeleteAvailable(): boolean {
  return configState.config?.features?.workspaceDelete === true
}

/**
 * Whether this deployment lets people talk to a project's personas by voice (`features.voice`: on by default in the
 * voice Regions, off with `-c voicePersonas=false`), so a persona offers Talk. The projects API refuses a session
 * without the voice personas either way.
 * Safe to call before config load (returns false).
 */
export function isVoiceAvailable(): boolean {
  return configState.config?.features?.voice === true
}

/**
 * Whether projects are per workspace (`features.projectsPerWorkspace`, the deployment's `-c workspacesNative=true`):
 * a workspace's projects are its own. The projects API decides either way (its 409 `workspace_required` outside a
 * workspace once on). Safe to call before config load (returns false, as an older config.json does).
 */
export function isProjectsPerWorkspace(): boolean {
  return configState.config?.features?.projectsPerWorkspace === true
}

/**
 * Whether a review page may be read with Amazon Bedrock web search (`features.bedrockWebSearch`): only `false` hides
 * it (an older config.json, without the key, and the time before the config loads offer it, as before). The
 * integrations API refuses the method under the EU inference scope either way.
 */
export function isBedrockWebSearchOffered(): boolean {
  return configState.config?.features?.bedrockWebSearch !== false
}

/**
 * Whether the app user pool takes passkeys (`features.passkey`, set by every deployment since 5.65).
 * Says nothing about the browser: services/passkey.ts `passkeySupported()` checks that.
 * Safe to call before config load (returns false).
 */
export function isPasskeyAvailable(): boolean {
  const config = configState.config
  return config?.features?.passkey === true && config.cognito.clientId !== ''
}

/**
 * The board user pool, or null when the deployment has none (or the config is
 * not loaded yet). The region is the app pool's: both pools live in the stack's region.
 */
export function getBoardPoolConfig(): BoardPoolConfig | null {
  const board = configState.config?.board
  if (!board) return null
  return { ...board, region: configState.config?.cognito.region ?? 'us-east-1' }
}

/**
 * The Event API hosts, or null when the deployment has none (the dev mock, an older stack) or the
 * config is not loaded yet: then nothing subscribes and every view polls as before.
 */
export function getRealtimeEndpoints(): RealtimeEndpoints | null {
  return configState.config?.realtime ?? null
}

/**
 * The Cognito hosted UI's origin (`https://<host>`), or null when the config names none (local dev, an
 * older config.json) or is not loaded yet.
 */
export function getHostedUiOrigin(): string | null {
  const host = configState.config?.cognito.hostedUiDomain
  return host ? `https://${host}` : null
}

async function fetchConfig(): Promise<RuntimeConfig> {
  try {
    const response = await fetch('/config.json', {
      cache: 'no-store', // Always fetch fresh config
    })

    if (!response.ok) {
      console.warn(`Failed to fetch /config.json (${response.status}), using env vars`)
      return getEnvConfig()
    }

    const data: unknown = await response.json()
    const parsed = RuntimeConfigSchema.safeParse(data)

    if (!parsed.success) {
      console.warn('Invalid config.json format, using env vars:', parsed.error.message)
      return getEnvConfig()
    }

    return parsed.data
  } catch (error) {
    console.warn('Error fetching config.json, using env vars:', error)
    return getEnvConfig()
  }
}

/** VITE_REALTIME_* (scripts/update-env.sh), only when both are set. */
function envRealtime(): { realtime?: RealtimeEndpoints } {
  const parsed = RealtimeConfigSchema.safeParse({
    httpDns: getEnvString('VITE_REALTIME_HTTP_DNS'),
    realtimeDns: getEnvString('VITE_REALTIME_DNS'),
  })
  return parsed.success ? { realtime: parsed.data } : {}
}

/**
 * Fallback: Get config from VITE_* environment variables.
 * Used for local development or when config.json is unavailable.
 */
function getEnvConfig(): RuntimeConfig {
  // Constructed as a literal boolean (=== 'true'), so this object is
  // schema-conformant BY CONSTRUCTION — which is what lets the invalid-env
  // fallback below reuse it verbatim. Single construction site on purpose.
  const features = {
    // Local development: VITE_ENABLE_WEB_SEARCH=true surfaces the web search
    // toggles without a deployed config.json.
    webSearch: getEnvString('VITE_ENABLE_WEB_SEARCH') === 'true',
    // VITE_ENABLE_ENGINEERING=true offers "New engineering flow" against the dev mock.
    engineering: getEnvString('VITE_ENABLE_ENGINEERING') === 'true',
    // VITE_ENABLE_WORKSPACE_DELETE=true offers "Delete workspace" against the dev mock (`npm run dev` sets it).
    workspaceDelete: getEnvString('VITE_ENABLE_WORKSPACE_DELETE') === 'true',
    // VITE_ENABLE_VOICE=true offers Talk on a persona against the dev mock's fake voice session (mock-voice.js).
    voice: getEnvString('VITE_ENABLE_VOICE') === 'true',
    // VITE_PROJECTS_PER_WORKSPACE=true runs the SPA as after the projects' switch against the dev mock (with the
    // mock's own, `PUT /__mock/workspaces {"enabled": true, "resolve": true}`, mock-workspaces.js).
    projectsPerWorkspace: getEnvString('VITE_PROJECTS_PER_WORKSPACE') === 'true',
    // VITE_BEDROCK_WEB_SEARCH=false runs the SPA as under the EU inference scope (no Bedrock web search method).
    bedrockWebSearch: getEnvString('VITE_BEDROCK_WEB_SEARCH') !== 'false',
  }
  const envConfig = {
    apiEndpoint: getEnvString('VITE_API_ENDPOINT'),
    cognito: {
      userPoolId: getEnvString('VITE_COGNITO_USER_POOL_ID'),
      clientId: getEnvString('VITE_COGNITO_CLIENT_ID'),
      region: getEnvString('VITE_COGNITO_REGION', 'us-east-1'),
    },
    features,
    ...envRealtime(),
  }

  // Validate env config
  const parsed = RuntimeConfigSchema.safeParse(envConfig)
  if (!parsed.success) {
    console.error('Invalid environment config:', parsed.error.message)
    // Partial env config is normal in local development (Cognito vars are
    // usually absent). Keep a valid VITE_API_ENDPOINT instead of discarding
    // it; otherwise point at the documented local mock port (`npm run mock`
    // serves http://localhost:3001, which the Vite /api proxy also targets).
    const fallbackEndpoint = urlPattern.test(envConfig.apiEndpoint)
      ? envConfig.apiEndpoint
      : 'http://localhost:3001'
    return {
      apiEndpoint: fallbackEndpoint,
      cognito: {
        userPoolId: '',
        clientId: '',
        region: 'us-east-1',
      },
      // Keep the feature flags: mock-only dev (no Cognito vars) is exactly
      // when this branch runs, and it's also exactly when the
      // VITE_ENABLE_WEB_SEARCH escape hatch is needed. Safe to reuse: the
      // shared `features` object above is boolean-by-construction.
      features,
    }
  }

  return parsed.data
}
