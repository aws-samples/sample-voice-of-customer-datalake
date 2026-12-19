/**
 * @fileoverview (7.607.00) A Registry listing's role card as `GET /agents/engineering/registry` answers it, for the
 * specs of a run's model field (its offer reads each launchable role's `runs_on`). (7.616.00) And Fable 5.2 there:
 * listings that hold it back for the account's data retention or enable it, the greyed note the field says, and the
 * run dialogs' table of Fable cases with the check each dialog's spec runs on it.
 */
import { within } from '@testing-library/react'
import { expect, vi } from 'vitest'
import { BEDROCK_MODELS } from '../pages/Agents/modelChoice'

/** A launchable role's card `id`, run on `runsOn` here, from its bundled template. */
export function launchableRoleCard(id: string, runsOn: 'native' | 'kiro') {
  return {
    kind: 'role', id, base_role: id, title: id, purpose: 'A role.', launchable: true,
    template: { version: 3, label: `${id}@template-3`, digest: 'sha256:b' },
    skill: { source: 'template', label: `${id}@template-3`, connection: null, version: null, provenance: 'template', template_version: 3 },
    model: 'global.anthropic.claude-sonnet-5-5', tools: ['read_file'], harness: 'converse', caps: {}, inputs: [], outputs: [],
    runs_on: runsOn,
  }
}

/** (7.616.00) Fable 5.2's Bedrock id, as the model field names it. */
const FABLE_MODEL_ID = BEDROCK_MODELS.fable

/** (7.616.00) The greyed Fable note's opening, the same whatever the mode: what a "no note" check looks for. */
const FABLE_NOTE_OPENING = /Fable needs this account's Bedrock data retention/

/** (7.616.00) The greyed Fable note with the recorded `mode`: the en locale's sentence (the server's English one
 *  equal). */
export function fableRetentionNote(mode: string): string {
  return "Fable needs this account's Bedrock data retention set to aws_review (Agent orchestration → Automations → "
    + `Set up or Change setup… → Before it can run), or choose another model; recorded as ${mode} at the last deploy. `
    + 'Changed since? Run your usual full deploy (npm run deploy:infra with the same -c flags, not CDK_DEPLOY_CHANGED=1) '
    + 'with a new -c modelAgreementRetry=<value> (letters, digits, . _ -; e.g. 20261218); with the switch on, inherit or '
    + 'default is set to aws_review; add -c engineeringFableRetention=false to only read it.'
}

/** (7.616.00) What a run dialog's listing says of Fable: held back by the account's data retention (recorded
 *  `inherit`), or enabled (it reads aws_review). */
type FableState = 'held' | 'enabled'

/** (7.616.00) A listing of two native roles, and with `kiro` a builder on Kiro too (the run then on both harnesses),
 *  with Fable `state`. */
export function fableListing(state: FableState, kiro = false) {
  const held = state === 'held'
  return {
    cards: [launchableRoleCard('fixer', 'native'), launchableRoleCard('hunter', 'native'),
      ...(kiro ? [launchableRoleCard('builder', 'kiro')] : [])],
    bedrock_enabled: held ? [] : [FABLE_MODEL_ID],
    // (the server's why only marks Fable held: the field says the locale's sentence with the mode, never this text)
    bedrock_refused: held ? { [FABLE_MODEL_ID]: 'held for retention' } : {},
    fable_retention_mode: held ? 'inherit' : 'aws_review',
  }
}

/** (7.616.00) How a model field shows Fable: a greyed option, an open one, or none. */
type FableShown = 'greyed' | 'open' | 'absent'

/** (7.616.00) How a model `select` shows its Fable option. */
function fableShownIn(select: HTMLElement): FableShown {
  const option = [...select.querySelectorAll('option')].find((item) => item.textContent === 'Fable 5.2 (native only)')
  if (option === undefined) return 'absent'
  return option.disabled ? 'greyed' : 'open'
}

/** (7.616.00) Whether the field shows a read listing's offer: no GPT 5.6 choice, which it lists only until the listing
 *  is read (any harness) or where every role runs on Kiro, never for these listings' native or mixed roles. */
const offerRead = (select: HTMLElement): boolean =>
  ![...select.querySelectorAll('option')].some((option) => option.textContent.startsWith('GPT 5.6'))

/** (7.616.00) A run dialog's Fable cases: the listing, and the Fable option and note the field then shows. */
export const FABLE_CASES: readonly { listing: string; state: FableState; kiro: boolean; fable: FableShown; note: boolean }[] = [
  { listing: 'held, every role native', state: 'held', kiro: false, fable: 'greyed', note: true },
  { listing: 'enabled, every role native', state: 'enabled', kiro: false, fable: 'open', note: false },
  { listing: 'held, a role on Kiro too', state: 'held', kiro: true, fable: 'absent', note: false },
]

/** (7.616.00) Once the field shows the listing's offer (never before), its Fable option and note in `root` are `want`'s:
 *  the note, where one is wanted, as the held listing records it (its mode, `inherit`, in it); none at all otherwise. */
export async function expectFableShown(select: HTMLElement, root: HTMLElement,
  want: (typeof FABLE_CASES)[number]): Promise<void> {
  await vi.waitFor(() => { expect(offerRead(select)).toBe(true) })
  expect(fableShownIn(select)).toBe(want.fable)
  if (want.note) expect(within(root).getByText(fableRetentionNote('inherit'))).toBeInTheDocument()
  else expect(within(root).queryByText(FABLE_NOTE_OPENING)).toBeNull()
}
