import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import { z } from 'zod'
import { getRuntimeConfig, isConfigLoaded } from '../runtimeConfig'
import { getEnvString } from '../lib/env'
import { isTrustedApiEndpoint } from '../lib/trustedOrigins'
import { isRecord } from '../lib/typeGuards'
import type { DateBasis } from '../api/types'
import { versionedPersist } from './persistVersion'
import { DEFAULT_DATE_BASIS, DEFAULT_TIME_RANGE, TIME_RANGES, type TimeRange } from './timeRanges'
import { userStorageName } from '../workspace/workspaceStorage'
import { useAuthStore } from './authStore'

/**
 * Return true when `endpoint` is safe to persist as the API endpoint.
 *
 * Delegates to {@link isTrustedApiEndpoint} from `lib/trustedOrigins` — the
 * single authoritative implementation shared with `api/baseUrl.ts`.
 *
 * An empty string is always safe (the "not configured" sentinel that falls
 * back to the `/api` relative-URL path in `getBaseUrl()`).
 */
const isAllowedApiEndpoint = isTrustedApiEndpoint

/** Return a copy of `obj` with `key` removed. */
function omitKey<T extends object, K extends keyof T>(obj: T, key: K): Omit<T, K> {
  const copy = { ...obj }
  Reflect.deleteProperty(copy, key)
  return copy
}

interface SourceConfig {
  enabled: boolean
  schedule: string // cron or rate
  credentials: Record<string, string>
}

export interface Config {
  apiEndpoint: string
  brandName: string
  brandHandles: string[]
  hashtags: string[]
  urlsToTrack: string[]
  /** Per-source settings kept in the browser, by source id (none by default: no source is named here). */
  sources: Record<string, SourceConfig>
}

interface ConfigStore {
  config: Config
  timeRange: TimeRange
  /** Rolling lookback (in days) used when timeRange is 'custom'. */
  customDays: number | null
  /**
   * Which date the time range filters on: 'imported' (when the data entered
   * the lake — historical default) or 'review' (when the customer wrote it).
   */
  dateBasis: DateBasis
  setConfig: (config: Partial<Config>) => void
  setTimeRange: (range: TimeRange) => void
  setCustomDays: (days: number | null) => void
  setDateBasis: (basis: DateBasis) => void
  syncWithRuntimeConfig: () => void
}

/** The default before 5.47.00 (persisted version 3), moved once to the new default. */
const OLD_DEFAULT_TIME_RANGE: TimeRange = '7d'

/**
 * Persisted version of 'voc-config': 2 = `'all'` means all time (was the 90-day
 * preset); 3 = the default moved from 7 days to 14 days (by imported date).
 */
const CONFIG_PERSIST_VERSION = 3

/** Pre-v2: `'all'` meant the "90 Days" preset, so it becomes `'90d'` instead of widening to all time. */
function upgradeAllToNinetyDays(persisted: Record<string, unknown>): Record<string, unknown> {
  return persisted['timeRange'] === 'all' ? { ...persisted, timeRange: '90d' } : persisted
}

/**
 * Pre-v3: a blob still holding the OLD default pair (7 days by imported date) moves to the new
 * default, once. A blob without `dateBasis` predates the basis picker and so was on 'imported'.
 * Any other stored choice (another range, or 7 days by review date) is kept.
 */
function upgradeOldDefault(persisted: Record<string, unknown>): Record<string, unknown> {
  const basis = persisted['dateBasis'] ?? DEFAULT_DATE_BASIS
  if (persisted['timeRange'] !== OLD_DEFAULT_TIME_RANGE || basis !== DEFAULT_DATE_BASIS) return persisted
  return { ...persisted, timeRange: DEFAULT_TIME_RANGE }
}

/**
 * Rewrite an older 'voc-config' blob into the current shape, one version step at a
 * time. Total: anything that is not a record, or already current, passes through unchanged.
 */
function upgradeConfigBlob(persisted: unknown, fromVersion: number): unknown {
  if (fromVersion >= CONFIG_PERSIST_VERSION || !isRecord(persisted)) return persisted
  const v2 = fromVersion < 2 ? upgradeAllToNinetyDays(persisted) : persisted
  return upgradeOldDefault(v2)
}

/** The persisted part of the store ('voc-config'), validated on rehydrate. */
const PersistedConfigSchema = z.object({
  config: z.object({
    apiEndpoint: z.string(),
    brandName: z.string(),
    brandHandles: z.array(z.string()),
    hashtags: z.array(z.string()),
    urlsToTrack: z.array(z.string()),
    sources: z.record(z.string(), z.object({
      enabled: z.boolean(),
      schedule: z.string(),
      credentials: z.record(z.string(), z.string()),
    })),
  }),
  timeRange: z.enum(TIME_RANGES),
  customDays: z.number().nullable(),
  dateBasis: z.enum(['imported', 'review']),
}).partial()

// Get runtime config values, with fallbacks for when config isn't loaded yet
function getApiEndpoint(): string {
  if (isConfigLoaded()) {
    const cfg = getRuntimeConfig()
    return cfg.apiEndpoint
  }
  return getEnvString('VITE_API_ENDPOINT')
}

type PersistedConfig = z.infer<typeof PersistedConfigSchema>

/** The data fields as a person with nothing saved starts: what a new record, or another user's switch, begins from. */
function defaultConfigData(): Required<PersistedConfig> {
  return {
    config: {
      apiEndpoint: getApiEndpoint(),
      brandName: '',
      brandHandles: [],
      hashtags: [],
      urlsToTrack: [],
      sources: {},
    },
    timeRange: DEFAULT_TIME_RANGE,
    customDays: null,
    dateBasis: DEFAULT_DATE_BASIS,
  }
}

/** The signed-in user's Cognito `sub` as the auth store holds it, `''` signed out (or a session saved before `sub`). */
function signedInSub(): string {
  return useAuthStore.getState().user?.sub ?? ''
}

/** A record's data fields, each one it lacks (or the whole record when it is not a valid one) at its default. */
function storedOrDefault(persisted: unknown): Required<PersistedConfig> {
  const parsed = PersistedConfigSchema.safeParse(persisted)
  const stored: PersistedConfig = parsed.success ? parsed.data : {}
  const defaults = defaultConfigData()
  return {
    config: stored.config ?? defaults.config,
    timeRange: stored.timeRange ?? defaults.timeRange,
    customDays: stored.customDays ?? defaults.customDays,
    dateBasis: stored.dateBasis ?? defaults.dateBasis,
  }
}

/**
 * The key the config is saved under for `sub` (since 8.00.00): each signed-in person's own, `voc-config:u/{sub}`
 * (inside a workspace `voc-config:w/{slug}:u/{sub}`), so a second person on the same browser never sees or changes the
 * first one's time range, date basis or cached brand. The shared record of earlier releases (`voc-config`) is read
 * only signed out, never carried into a person's: it held UI preferences only. Nothing on the server changes.
 */
const configStorageKeyFor = (sub: string) => userStorageName('voc-config', sub)

/** The key this page load's config is saved under now: follows sign-in and sign-out ({@link useAuthStore}). */
const configKeyState = { current: configStorageKeyFor(signedInSub()) }

/** The key the config is saved under now (Account → This browser's reset keeps it and this person's other records). */
export const configStorageKey = (): string => configKeyState.current

export const useConfigStore = create<ConfigStore>()(
  persist(
    (set, get) => ({
      ...defaultConfigData(),
      setConfig: (newConfig) => {
        // If an apiEndpoint is supplied, validate it at the store boundary.
        // An out-of-allowlist value is discarded so the store never holds a
        // value that would cause a token to be sent to a foreign host.
        if (newConfig.apiEndpoint !== undefined && !isAllowedApiEndpoint(newConfig.apiEndpoint)) {
          if (import.meta.env.DEV) {
            // Surface the rejection during development so engineers know why
            // their typed value was not persisted. Vite tree-shakes this branch
            // in production builds, so it never reaches end-users.
            console.warn(
              '[configStore] setConfig: apiEndpoint rejected — not in the trusted-origin allowlist:',
              newConfig.apiEndpoint,
            )
          }
          const safeFields = omitKey(newConfig, 'apiEndpoint')
          if (Object.keys(safeFields).length > 0) {
            set((state) => ({ config: { ...state.config, ...safeFields } }))
          }
          return
        }
        set((state) => ({ config: { ...state.config, ...newConfig } }))
      },
      setTimeRange: (range) => set({ timeRange: range }),
      setCustomDays: (days) => set({ customDays: days }),
      setDateBasis: (basis) => set({ dateBasis: basis }),
      /**
       * Syncs the store's apiEndpoint with the runtime config.
       *
       * This ensures first-time users get the correct API endpoint from the
       * deployed config.json rather than relying on localStorage.
       *
       * It also handles the "stale persisted value" case: if a user already
       * has an out-of-allowlist value saved (e.g. from a build that lacked this
       * validation), that value is overwritten with the authoritative runtime
       * config endpoint so no further requests are made to the foreign host.
       */
      syncWithRuntimeConfig: () => {
        if (isConfigLoaded()) {
          const runtimeConfig = getRuntimeConfig()
          const currentConfig = get().config

          // Always override if the currently stored endpoint is not in the
          // allowlist — this is the key defence against already-persisted bad
          // values. Also override when the runtime config has a different
          // valid endpoint (first-time deployment, environment change, etc.).
          // Schema-validated (`RuntimeConfigSchema`), so always a string.
          const runtimeEndpoint = runtimeConfig.apiEndpoint
          const storedIsAllowed = isAllowedApiEndpoint(currentConfig.apiEndpoint)
          const needsUpdate: boolean = !storedIsAllowed || (
            runtimeEndpoint !== '' && runtimeEndpoint !== currentConfig.apiEndpoint
          )

          if (needsUpdate) {
            set((state) => ({
              config: { ...state.config, apiEndpoint: runtimeEndpoint }
            }))
          }
        }
      }
    }),
    {
      // Per workspace inside one (workspace/workspaceStorage.ts), and per signed-in user.
      name: configKeyState.current,
      // The data fields only — exactly what was persisted before (functions
      // never serialise), now named so the shape can be versioned.
      partialize: (state): PersistedConfig => ({
        config: state.config,
        timeRange: state.timeRange,
        customDays: state.customDays,
        dateBasis: state.dateBasis,
      }),
      ...versionedPersist(PersistedConfigSchema, {
        version: CONFIG_PERSIST_VERSION,
        upgrade: upgradeConfigBlob,
      }),
    }
  )
)

/**
 * A sign-in, a sign-out or another person's sign-in moves the config to that person's own record: it is read (or,
 * with none, the defaults are in view) and nothing of the previous person's is written to it.
 */
useAuthStore.subscribe((state, previous) => {
  const sub = state.user?.sub ?? ''
  if (sub === (previous.user?.sub ?? '')) return
  configKeyState.current = configStorageKeyFor(sub)
  // From a switch on, a record read starts from the defaults, never from what is in memory: the previous person's
  // choices must not show through a record that lacks a field, or holds none (localStorage is untrusted, so the
  // record is validated too). The load's first read keeps the default merge, as before.
  useConfigStore.persist.setOptions({
    name: configKeyState.current,
    merge: (persisted, current) => ({ ...current, ...storedOrDefault(persisted) }),
  })
  // The person's record may name an endpoint config.json no longer does (a replaced API stack): the runtime config
  // decides it again once the record is read, as the page load's sync does for the signed-out record (App.tsx).
  void useConfigStore.persist.rehydrate().then(() => { useConfigStore.getState().syncWithRuntimeConfig() })
})
