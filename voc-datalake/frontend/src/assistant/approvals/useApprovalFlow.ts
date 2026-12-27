/**
 * @fileoverview The approval card's state machine.
 *
 * pending → (declining ⇄ pending) → executing → resolved, or pending → resolved
 * on decline / dismiss. Pending/declining is local to the card; executing and
 * resolved live in the shared execution store keyed by interrupt id, so a card
 * that remounts (panel toggle, navigation, `/chat` and the floating panel on one
 * thread) renders the same phase and can never send the write a second time.
 * `beginExecution` is the single-flight claim, and only the caller whose
 * `settleExecution` records the outcome reports it through `onResolve`.
 *
 * @module assistant/approvals/useApprovalFlow
 */
import { useCallback, useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { useIsAdmin } from '../../store/authStore'
import { useBrandEditRight } from '../../pages/Settings/useBrandEditRight'
import { safeErrorMessage } from './safeError'
import type { ShownRecord } from './shown'
import { beginExecution, isExecuting, settleExecution, useExecutionEntry } from './executionStore'
import type { ToolOutcome } from '../toolOutcome'
import type { ApprovalResolution, WriteToolDefinition, WriteToolExecutionContext } from '../types'

type CardPhase =
  | { phase: 'pending' }
  | { phase: 'declining' }
  | { phase: 'executing' }
  | { phase: 'resolved'; outcome: ToolOutcome }

interface FlowOptions {
  interruptId: string
  toolCallId: string
  onResolve: (resolution: ApprovalResolution) => void
}

/**
 * What an approved write runs with: the user's own query client and admin rights (the `admins` group, and the
 * scope's admin as the server applies it: `require_settings_admin`), what the card showed (`shown`), and the
 * conversation. One builder for every place an approval is answered (the card, the document canvas).
 */
export function useExecutionContext(
  shown: ShownRecord, conversationId: string | undefined,
): WriteToolExecutionContext & { readonly isAdmin: boolean; readonly scopeAdmin: boolean } {
  const queryClient = useQueryClient()
  const isAdmin = useIsAdmin()
  const scopeAdmin = useBrandEditRight(isAdmin)
  return { queryClient, shown, isAdmin, scopeAdmin, ...(conversationId === undefined ? {} : { conversationId }) }
}

export function useApprovalFlow({ interruptId, toolCallId, onResolve }: FlowOptions) {
  const [local, setLocal] = useState<'pending' | 'declining'>('pending')
  const shared = useExecutionEntry(interruptId)
  const state: CardPhase = shared ?? { phase: local }

  const finish = useCallback((outcome: ToolOutcome) => {
    if (settleExecution(interruptId, outcome)) onResolve({ interruptId, toolCallId, outcome })
  }, [interruptId, toolCallId, onResolve])

  const approve = useCallback(async (definition: WriteToolDefinition, args: unknown, ctx: WriteToolExecutionContext) => {
    if (!beginExecution(interruptId)) return
    try {
      const result = await definition.execute(args, ctx)
      finish({
        status: 'executed',
        summary: result.summary,
        ...(result.data === undefined ? {} : { data: result.data }),
      })
    } catch (error) {
      finish({ status: 'failed', error: safeErrorMessage(error) })
    }
  }, [interruptId, finish])

  const decline = useCallback((reason?: string) => {
    if (isExecuting(interruptId)) return
    finish(reason === undefined || reason === '' ? { status: 'declined' } : { status: 'declined', reason })
  }, [interruptId, finish])

  const startDecline = useCallback(() => {
    if (shared === undefined) setLocal('declining')
  }, [shared])

  const cancelDecline = useCallback(() => {
    if (shared === undefined) setLocal('pending')
  }, [shared])

  return { state, approve, decline, startDecline, cancelDecline }
}
