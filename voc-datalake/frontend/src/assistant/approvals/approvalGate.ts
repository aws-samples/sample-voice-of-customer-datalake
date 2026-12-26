/**
 * @fileoverview The pure decisions behind the approval card: are the args
 * valid, is the tool destructive, may Approve be pressed right now.
 *
 * @module assistant/approvals/approvalGate
 */
import { holdsAdminFor } from '@stream/assistant/contract'
import type { AdminRights } from '@stream/assistant/contract'
import type { ApprovalInterrupt, WriteToolDefinition } from '../types'
import type { Expiry } from './useExpiry'

/** Validation problems listed on the card (the rest are summarised by the first few). */
const MAX_LISTED_PROBLEMS = 5

export type ArgsCheck =
  | { ok: true; args: unknown }
  | { ok: false; problems: string[] }

export function checkArgs(definition: WriteToolDefinition | undefined, args: unknown): ArgsCheck {
  if (definition === undefined) return { ok: false, problems: [] }
  const parsed = definition.argsSchema.safeParse(args)
  if (parsed.success) return { ok: true, args: parsed.data }
  return {
    ok: false,
    problems: parsed.error.issues.slice(0, MAX_LISTED_PROBLEMS).map((issue) => {
      const path = issue.path.map(String).join('.')
      return path === '' ? issue.message : `${path}: ${issue.message}`
    }),
  }
}

/**
 * Whether Approve is held because the approver lacks the admin an admin-only tool needs where the request acts
 * (8.00.00, G5): the scope's (a workspace's own admin role inside one), the user directory's the `admins` group, as
 * the stream offered the tool (contract `holdsAdminFor`). The server decides the write either way.
 */
export function isAdminBlocked(definition: Pick<WriteToolDefinition, 'name' | 'adminOnly'> | undefined, rights: AdminRights): boolean {
  return definition?.adminOnly === true && !holdsAdminFor(definition.name, rights)
}

/** Destructive if EITHER side says so — the stricter reading wins. */
export function isDestructive(interrupt: ApprovalInterrupt, definition: WriteToolDefinition | undefined): boolean {
  return interrupt.metadata?.risk === 'destructive' || definition?.risk === 'destructive'
}

export interface GateInput {
  definition: WriteToolDefinition | undefined
  check: ArgsCheck
  expiry: Expiry
  adminBlocked: boolean
  destructive: boolean
  confirmed: boolean
  disabled: boolean
  phase: 'pending' | 'declining' | 'executing'
  /** The preview holds Approve (shown.ts ApprovalHoldContext): what the card needs is not in yet. */
  held?: boolean
}

export function isApprovable(input: GateInput): boolean {
  const { definition, check, expiry, adminBlocked, destructive, confirmed, disabled, phase, held = false } = input
  if (definition === undefined || !check.ok) return false
  if (expiry.expired || adminBlocked || disabled || held || phase !== 'pending') return false
  return !destructive || confirmed
}
