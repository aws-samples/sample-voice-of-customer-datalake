/**
 * @fileoverview (7.607.00) What a run's model field offers (Run now, Start a run, Restart run): the harness the
 * deployment's launchable roles run on and the Bedrock models it enables, read from the Registry's listing, so the
 * field never offers a choice the run's start refuses (Fable where it is not enabled natively or, 8.00.00, where the
 * Kiro key lists no Fable model for a role on Kiro, a GPT 5.6 choice where a role runs natively). Until it is read, or
 * for someone the Registry does not answer, the field is for `any` harness, as before.
 *
 * @module pages/Agents/useRunModelOffer
 */
import { useQuery } from '@tanstack/react-query'
import { engineeringRegistryApi, engineeringRegistryKeys } from '../../api/engineeringRegistryApi'
import { useConfigStore } from '../../store/configStore'
import { checkRefuses, fableUnlisted, modelIssue, notOffered, runHarness } from './modelChoice'
import type { ModelDraft, RunHarness } from './modelChoice'

export interface RunModelFieldOffer {
  readonly harness: RunHarness
  readonly enabled: readonly string[] | null
  /** What an "Other model…" id is checked against before the start: the enabled models where a native role takes
   *  the choice (`native`, `mixed`), else none (`modelChoice.modelIssue`). */
  readonly check: readonly string[] | null
  /** (7.616.00) The models held back for the account's data retention, with why (the listing's `bedrock_refused`), and
   *  the mode recorded: the field greys Fable with the note, as the Registry's role page does. */
  readonly refused: Readonly<Record<string, string>>
  readonly retentionMode: string
  /** (8.00.00) The Fable model the Kiro key lists (the listing's `kiro.fable`), a run's Fable on its roles on Kiro;
   *  null: none listed (the start refuses it there); undefined: not read yet. */
  readonly kiroFable?: string | null
}

/** Whether a run's ``draft`` keeps its dialog from starting: an Other id off its shape or not enabled where checked, or
 *  a named pick the offer's harness does not take (``notOffered``), or (8.00.00) Fable where a role runs on Kiro and the
 *  Kiro key lists no Fable model (``fableUnlisted``: its note says how to fix it; an Other id naming Fable is the
 *  start's to judge, in its words), or a pick the model check refuses (``checkRefuses``, the Registry's own rule: its
 *  why said at the field). A Fable held for the data retention is not enabled, so it is refused as any pick not
 *  offered. */
export function blocksStart(draft: ModelDraft,
  offer: Pick<RunModelFieldOffer, 'harness' | 'enabled' | 'check' | 'refused' | 'kiroFable'>): boolean {
  return modelIssue(draft, offer.check, offer.refused) !== null
    || notOffered(draft.pick, offer.harness, offer.enabled, offer.kiroFable)
    || fableUnlisted(draft.pick, offer.harness, offer.kiroFable) || checkRefuses(draft, offer.harness, offer.refused)
}

/** The listing is read at most once in this long, whichever dialog opens. */
const OFFER_STALE_MS = 5 * 60_000

/** ``active``: whether the field is shown (no read otherwise). Every launchable role here decides (a role whose card
 *  is not launchable runs no model session, so a run's choice never reaches it), never a run's agents so far: a
 *  start (a restart's too) checks every role of the run's flow, launched yet or not, so this never offers a choice
 *  some role's start refuses (it may hide one a flow on one harness would take). */
export function useRunModelOffer(active = true): RunModelFieldOffer {
  const configured = useConfigStore((s) => s.config.apiEndpoint) !== ''
  const read = useQuery({ queryKey: engineeringRegistryKeys.offer(), queryFn: engineeringRegistryApi.offer,
    enabled: configured && active, retry: false, retryOnMount: false, staleTime: OFFER_STALE_MS })
  if (read.data === undefined) return { harness: 'any', enabled: null, check: null, refused: {}, retentionMode: 'unknown' }
  const harness = runHarness(Object.values(read.data.runsOn))
  return { harness, enabled: read.data.enabled, check: harness === 'native' || harness === 'mixed' ? read.data.enabled : null,
    refused: read.data.refused, retentionMode: read.data.retentionMode, kiroFable: read.data.kiroFable }
}
