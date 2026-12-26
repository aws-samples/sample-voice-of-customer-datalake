/**
 * @fileoverview The caller's own agent decision email (`GET|PUT /settings/my-decision-email`, settings Lambda,
 * `lambda/shared/agent_decision_mail_routes.py`; 8.00.00, G258).
 *
 * Off by default, per person and per workspace (the request's `X-Workspace-Id`, as every `/settings/my-*` route).
 * `available` is the server's answer to whether this deployment sends email (`-c emailFrom`): without it Account
 * hides the setting, and a save would be refused (403). Turning it on asks for an email when an agent run waits for a
 * decision the person can see on Home (the scope's admins, else the agent's owner); the server decides who gets one
 * at each send.
 *
 * Every response is normalized through a lenient Zod schema: a drifted or missing field reads as off.
 *
 * @module api/decisionEmailApi
 */
import { z } from 'zod'
import { fetchApi } from './client'
import { put } from './requestKit'
import { optionalText } from './schemaList'
import { isSupportedLanguage, supportedLanguages } from '../i18n/languages'
import type { SupportedLanguage } from '../i18n/languages'

const DecisionEmailSchema = z.object({
  available: z.boolean().catch(false),
  enabled: z.boolean().catch(false),
  language: z.enum(supportedLanguages).catch('en'),
  updated_at: optionalText,
}).catch({ available: false, enabled: false, language: 'en', updated_at: undefined })
type DecisionEmail = z.output<typeof DecisionEmailSchema>

/** Nothing read yet, or an unreadable answer: unavailable and off. */
export const DEFAULT_DECISION_EMAIL: DecisionEmail = DecisionEmailSchema.parse({})

export function normalizeDecisionEmail(raw: unknown): DecisionEmail {
  return DecisionEmailSchema.parse(raw)
}

/** A PUT names what it changes: on or off, in the language the person uses the app in. */
interface DecisionEmailChanges {
  enabled: boolean
  language?: SupportedLanguage
}

/** The save's body: on or off, with the app's language when it is one of the UI languages (the email's language). */
export function decisionEmailChanges(enabled: boolean, appLanguage: string): DecisionEmailChanges {
  return isSupportedLanguage(appLanguage) ? { enabled, language: appLanguage } : { enabled }
}

/** The cache key of one scope's setting: the workspace's id, `''` outside one (as the brief keys its own). */
export const decisionEmailKey = (workspaceId: string) => ['settings', 'my-decision-email', workspaceId] as const

const PATH = '/settings/my-decision-email'

export const decisionEmailApi = {
  get: async (): Promise<DecisionEmail> => normalizeDecisionEmail(await fetchApi<unknown>(PATH)),
  save: async (changes: DecisionEmailChanges): Promise<DecisionEmail> =>
    normalizeDecisionEmail(await fetchApi<unknown>(PATH, put(changes))),
}
