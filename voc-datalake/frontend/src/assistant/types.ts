/**
 * Unified assistant — interfaces between the assistant runtime/UI and the
 * write-tool (human-in-the-loop) module.
 *
 * The runtime renders `<ApprovalCard>` (from `./approvals/ApprovalCard`) for each
 * pending AG-UI interrupt, and resumes the thread once every card resolved.
 * The approvals module owns the per-tool argument schemas, previews and REST
 * executors (`./approvals/registry`).
 */
import type { ComponentType } from 'react'
import type { QueryClient } from '@tanstack/react-query'
import type { z } from 'zod'
import type { ClientToolName, PageContext } from '@stream/assistant/contract'
import type { ToolOutcome } from './toolOutcome'
import type { ShownRecord } from './approvals/shown'
import type { Translate } from '@/i18n/translate'

/** A tool call the model made, with its arguments already JSON-parsed. */
export interface AssistantToolCall {
  id: string
  name: string
  args: unknown
}

/** The subset of an AG-UI `Interrupt` the approval UI needs. */
export interface ApprovalInterrupt {
  id: string
  toolCallId: string
  message?: string
  expiresAt?: string
  metadata?: { toolName?: string; risk?: 'write' | 'destructive'; projectId?: string }
}

export interface ApprovalResolution {
  interruptId: string
  toolCallId: string
  outcome: ToolOutcome
}

export interface ApprovalCardProps {
  interrupt: ApprovalInterrupt
  toolCall: AssistantToolCall
  page: PageContext
  /** Called exactly once, after the write executed/failed or was declined. */
  onResolve: (resolution: ApprovalResolution) => void
  /** True while the thread is streaming or the card belongs to a stale run. */
  disabled?: boolean
  /** The conversation (thread) id, passed to the executor. */
  conversationId?: string
}

export interface WriteToolExecutionContext {
  queryClient: QueryClient
  /** What the approval card displayed (job window/language, brand base); executors write exactly that. */
  shown?: ShownRecord
  /** The conversation the card belongs to (a plan records where it was approved). */
  conversationId?: string
  /** Whether the approver is in the deployment's `admins` group (the plan check's allowed packs, the user directory). */
  isAdmin?: boolean
  /** Whether the approver administers the scope the request acts in: inside a workspace its admin role there, outside
   *  one the `admins` group (@stream/assistant/contract `AdminRights.scope`; Settings/useBrandEditRight.ts). Absent:
   *  the same as `isAdmin`. */
  scopeAdmin?: boolean
}

export interface WriteToolDefinition<A = unknown> {
  name: ClientToolName
  argsSchema: z.ZodType<A>
  risk: 'write' | 'destructive'
  adminOnly?: boolean
  /** Translated one-line title for the approval card. */
  title: (args: A, t: Translate) => string
  /** Optional rich preview (e.g. a document diff). */
  Preview?: ComponentType<{ args: A; page: PageContext }>
  /** Execute through the existing REST client; resolves to the executed summary. */
  execute: (args: A, ctx: WriteToolExecutionContext) => Promise<{ summary: string; data?: unknown }>
  /**
   * Optional in-app link shown on the resolved card once the write executed (e.g. the new scraper). `data` is the
   * executed outcome's data, for a link to what the write created (a new form's id).
   */
  resultLink?: (args: A, data?: unknown) => ResultLink | undefined
  /** The Approve button's label (an `assistantTools` key), when not the plain "Approve" ("Approve and create"). */
  approveLabelKey?: string
}

/** An in-app path (always starts with a single `/`) and the translation key of its label. */
export interface ResultLink {
  to: string
  labelKey: string
}
