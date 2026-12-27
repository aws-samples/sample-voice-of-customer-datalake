/**
 * @fileoverview The model choice (7.58.00): the named choices and what each runs on Kiro and on the native harness,
 * Kiro's name for a Claude Bedrock id, a typed id's shape, the form's state both ways, what keeps an other id from being saved, and the short names the
 * run page and the canvas read for Bedrock's and Kiro's ids.
 */
import { describe, it, expect } from 'vitest'
import { modelShortName } from '../../components/WorkflowEditor/nodes/nodeText'
import {
  BEDROCK_MODELS, KIRO_MODELS, NAMED_MODEL_CHOICES, choicesOn, draftOf, fableUnlisted, isModelId, kiroName, listedFableFor,
  modelChoiceOf, modelIssue, modelOn, otherModelsOn, runHarness,
} from './modelChoice'
import type { ModelDraft } from './modelChoice'

const DEFAULT = 'global.anthropic.claude-sonnet-5-5'
const FABLE = 'global.anthropic.claude-fable-5-2'

describe('modelChoice', () => {
  it('names Auto, the three 5.5 models, Fable 5.2 and the GPT 5.6 three, as the backend maps them', () => {
    expect(NAMED_MODEL_CHOICES).toStrictEqual(['auto', 'opus', 'sonnet', 'haiku', 'fable', 'sol', 'terra', 'luna'])
    expect(KIRO_MODELS).toStrictEqual({ auto: 'auto', opus: 'claude-opus-5.5', sonnet: 'claude-sonnet-5.5', haiku: 'claude-haiku-5.5',
      sol: 'gpt-5.6-sol', terra: 'gpt-5.6-terra', luna: 'gpt-5.6-luna' })
    expect(BEDROCK_MODELS).toStrictEqual({ opus: 'global.anthropic.claude-opus-5-5', sonnet: DEFAULT,
      haiku: 'global.anthropic.claude-haiku-5-5', fable: FABLE })
  })

  it.each([
    ['auto', 'kiro', 'auto'], ['auto', 'native', DEFAULT], ['opus', 'kiro', 'claude-opus-5.5'],
    ['haiku', 'native', 'global.anthropic.claude-haiku-5-5'], ['claude-sonnet-5.5', 'kiro', 'claude-sonnet-5.5'],
    ['global.anthropic.claude-opus-5-5', 'native', 'global.anthropic.claude-opus-5-5'], [null, 'kiro', 'claude-sonnet-5.5'],
    ['', 'native', DEFAULT], ['global.anthropic.claude-opus-5', 'kiro', 'claude-opus-5'], ['my-model', 'kiro', 'my-model'],
    ['fable', 'native', FABLE], ['sol', 'kiro', 'gpt-5.6-sol'], ['luna', 'kiro', 'gpt-5.6-luna'],
    // (8.00.00: Fable on Kiro with no listed Fable known, as it is; a GPT choice refused natively, as it is)
    ['fable', 'kiro', 'fable'], ['terra', 'native', 'terra'],
  ] as const)('runs %s on the %s harness as %s', (choice, harness, model) => {
    expect(modelOn(choice, harness, DEFAULT)).toBe(model)
  })

  it('runs a Fable choice on Kiro as the Fable model the Kiro key lists (8.00.00)', () => {
    expect([modelOn('fable', 'kiro', DEFAULT, 'claude-fable-5.2'), modelOn(FABLE, 'kiro', DEFAULT, 'Claude-Fable-5.2-Preview'),
      modelOn('fable', 'native', DEFAULT, 'claude-fable-5.2')]).toStrictEqual(['claude-fable-5.2', 'Claude-Fable-5.2-Preview', FABLE])
  })

  it('offers Kiro\'s own (Auto, GPT 5.6) on Kiro, Fable on both harnesses, every choice for a run, unless saved so', () => {
    const all = ['', 'auto', 'opus', 'sonnet', 'haiku', 'fable', 'sol', 'terra', 'luna', 'other']
    const native = ['', 'opus', 'sonnet', 'haiku', 'fable', 'other']
    expect([choicesOn('kiro'), choicesOn('any'), choicesOn('native')]).toStrictEqual([all, all, native])
    expect(choicesOn('native', 'auto')).toStrictEqual(['', 'auto', 'opus', 'sonnet', 'haiku', 'fable', 'other'])
    // (8.00.00: on Kiro whether or not the key lists a Fable model: the note says why a save is refused)
    expect([choicesOn('kiro', '', null, null), choicesOn('kiro', '', null, 'claude-fable-5.2')]).toStrictEqual([all, all])
  })

  it('makes a run\'s field one harness when its roles share it, mixed when they do not, any when unknown (7.607.00)', () => {
    expect([runHarness(['native', 'native']), runHarness(['kiro']), runHarness(['native', 'kiro']), runHarness([])]).toStrictEqual(
      ['native', 'kiro', 'mixed', 'any'])
    expect(choicesOn('mixed')).toStrictEqual(['', 'auto', 'opus', 'sonnet', 'haiku', 'fable', 'other'])
    expect(choicesOn('mixed', 'luna')).toContain('luna')
  })

  it('offers a run on both harnesses Fable only where it is enabled natively and the Kiro key lists one (8.00.00)', () => {
    expect([choicesOn('mixed', '', [DEFAULT, FABLE], 'claude-fable-5.2'), choicesOn('mixed', '', [DEFAULT, FABLE], null),
      choicesOn('mixed', '', [DEFAULT], 'claude-fable-5.2')].map((picks) => picks.includes('fable'))).toStrictEqual(
      [true, false, false])
    expect([fableUnlisted('fable', 'kiro', null), fableUnlisted('fable', 'mixed', null), fableUnlisted('fable', 'kiro', 'x'),
      fableUnlisted('fable', 'kiro'), fableUnlisted('fable', 'native', null), fableUnlisted('opus', 'kiro', null)]).toStrictEqual(
      [true, true, false, false, false, false])
  })

  it('offers Fable on the native harness only where this deployment enables it, or where it is saved', () => {
    expect(choicesOn('native', '', [DEFAULT])).toStrictEqual(['', 'opus', 'sonnet', 'haiku', 'other'])
    expect(choicesOn('native', '', [DEFAULT, FABLE])).toStrictEqual(['', 'opus', 'sonnet', 'haiku', 'fable', 'other'])
    expect(choicesOn('native', 'fable', [DEFAULT])).toContain('fable')
    expect(choicesOn('any', '', [DEFAULT])).toContain('fable')
  })

  it('lists a native role\'s other models: the enabled ones beyond the named three, sorted, a saved one first', () => {
    const enabled = [...Object.values(BEDROCK_MODELS), 'global.anthropic.claude-opus-5', 'global.anthropic.claude-opus-4-8']
    expect(otherModelsOn(enabled, '')).toStrictEqual(['global.anthropic.claude-opus-4-8', 'global.anthropic.claude-opus-5'])
    expect(otherModelsOn(enabled, ' global.anthropic.claude-opus-5 ')).toStrictEqual(['global.anthropic.claude-opus-4-8',
      'global.anthropic.claude-opus-5'])
    expect(otherModelsOn(Object.values(BEDROCK_MODELS), 'gone-model')).toStrictEqual(['gone-model'])
    expect(otherModelsOn([], '')).toStrictEqual([])
  })

  it('names a Claude Bedrock id by Kiro\'s name, as the backend does, and any other id as it is', () => {
    const ids = [DEFAULT, 'global.anthropic.claude-haiku-4-5-20251001-v1:0', 'anthropic.claude-opus-5', 'us.anthropic.claude-sonnet-5-5',
      'openai.gpt-5.6-luna', 'claude-sonnet-5.5']
    expect(ids.map(kiroName)).toStrictEqual(['claude-sonnet-5.5', 'claude-haiku-4.5', 'claude-opus-5', 'claude-sonnet-5.5',
      'openai.gpt-5.6-luna', 'claude-sonnet-5.5'])
  })

  it('takes a model id of its shape and refuses spaces, a URL, a leading mark and anything past 128 characters', () => {
    const good = ['claude-sonnet-5.5', 'global.anthropic.claude-opus-5-5', 'arn:aws:bedrock:us-east-1:1:inference-profile/x', 'a',
      'a'.repeat(128)]
    const bad = ['', ' claude', 'claude sonnet', 'https://example.com/m', '-claude', '.x', 'a'.repeat(129), 'model?x=1']
    expect(good.filter((id) => !isModelId(id))).toStrictEqual([])
    expect(bad.filter((id) => isModelId(id))).toStrictEqual([])
  })

  it('reads a stored choice into the form and back, an other id trimmed', () => {
    expect([draftOf(null), draftOf('sonnet'), draftOf('claude-sonnet-5.5')]).toStrictEqual([
      { pick: '', other: '' }, { pick: 'sonnet', other: '' }, { pick: 'other', other: 'claude-sonnet-5.5' }])
    const drafts: ModelDraft[] = [{ pick: '', other: 'x' }, { pick: 'haiku', other: '' }, { pick: 'other', other: '  my-model  ' }]
    expect(drafts.map(modelChoiceOf)).toStrictEqual([null, 'haiku', 'my-model'])
  })

  it('says why an other id cannot be saved: none, off its shape, or (native) not enabled here', () => {
    const enabled = [DEFAULT]
    const issues = [
      modelIssue({ pick: 'opus', other: '' }, enabled), modelIssue({ pick: 'other', other: '   ' }),
      modelIssue({ pick: 'other', other: 'two words' }), modelIssue({ pick: 'other', other: 'global.anthropic.claude-opus-5' }, enabled),
      modelIssue({ pick: 'other', other: DEFAULT }, enabled), modelIssue({ pick: 'other', other: 'claude-sonnet-5.5' }),
    ]
    expect(issues).toStrictEqual([null, 'empty', 'format', 'notEnabled', null, null])
  })

  it('runs a Fable id typed as the Kiro key lists it itself, and anything else on the first listed Fable (8.00.00)', () => {
    const listed = ['claude-fable-5.2', 'claude-fable-5.2-1m']
    const runs = [listedFableFor('claude-fable-5.2-1m', listed[0] ?? null, listed),
      listedFableFor('claude-fable-5.3', listed[0] ?? null, listed), listedFableFor('fable', listed[0] ?? null, listed),
      listedFableFor('claude-opus-5.5', listed[0] ?? null, [...listed, 'claude-opus-5.5']), listedFableFor(null, null, [])]
    expect(runs).toStrictEqual(['claude-fable-5.2-1m', 'claude-fable-5.2', 'claude-fable-5.2', 'claude-fable-5.2', null])
    expect(modelOn('claude-fable-5.2-1m', 'kiro', DEFAULT, listedFableFor('claude-fable-5.2-1m', 'claude-fable-5.2', listed)))
      .toBe('claude-fable-5.2-1m')
  })

  it('gives Bedrock\'s and Kiro\'s ids the same short name, and Kiro\'s auto its own', () => {
    const ids = [DEFAULT, 'claude-sonnet-5.5', 'claude-opus-5.5', 'global.anthropic.claude-haiku-4-5-20251001-v1:0',
      'global.anthropic.claude-opus-5', 'auto', 'arn:aws:bedrock:us-east-1:1:inference-profile/custom']
    expect(ids.map(modelShortName)).toStrictEqual(['Sonnet 5.5', 'Sonnet 5.5', 'Opus 5.5', 'Haiku 4.5', 'Opus 5', 'Auto', 'custom'])
    expect(modelShortName(FABLE)).toBe('Fable 5.2')
  })
})
