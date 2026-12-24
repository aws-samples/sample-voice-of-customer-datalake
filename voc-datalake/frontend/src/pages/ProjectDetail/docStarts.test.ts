/** docStarts.ts (7.223.00): each selected type settled on its own; a retry asks only for the rest. */
import { describe, it, expect, vi } from 'vitest'
import { DocStartError, startDocuments, startedSoFar } from './docStarts'
import type { DocType } from '../../api/types'

/** What starting the PRD and the PR/FAQ throws, `started` having started already (its answer when nothing is thrown). */
function refusalOf(started: DocType[], start: (docType: DocType) => Promise<string>): Promise<unknown> {
  return startDocuments(['prd', 'prfaq'], started, start).catch((error: unknown) => error)
}

describe('startDocuments', () => {
  it('asks for nothing when every selected type has started already', async () => {
    const start = vi.fn<(docType: DocType) => Promise<string>>()

    expect(await startDocuments(['prd', 'prfaq'], ['prfaq', 'prd'], start)).toStrictEqual([])
    expect(start).not.toHaveBeenCalled()
  })

  it('names each refusal and the types that started', async () => {
    const refused = new Error('refused')
    const start = vi.fn((docType: DocType) => (docType === 'prfaq'
      ? Promise.reject(refused) : Promise.resolve(docType)))

    const failure = await refusalOf([], start)

    expect(failure).toStrictEqual(new DocStartError([{ docType: 'prfaq', error: refused }], ['prd']))
    expect(startedSoFar(failure)).toStrictEqual(['prd'])
  })

  it('keeps the earlier starts and asks only for the rest', async () => {
    const refused = new Error('refused')
    const start = vi.fn<(docType: DocType) => Promise<string>>().mockRejectedValue(refused)

    const failure = await refusalOf(['prfaq'], start)

    expect(failure).toStrictEqual(new DocStartError([{ docType: 'prd', error: refused }], ['prfaq']))
    expect(start.mock.calls.map(([docType]) => docType)).toStrictEqual(['prd'])
  })

  it('names a type whose start throws before it sends anything, never dropping it', async () => {
    const broken = new Error('no title')
    const start = vi.fn((docType: DocType) => {
      if (docType === 'prd') throw broken
      return Promise.resolve(docType)
    })

    const failure = await refusalOf([], start)

    expect(failure).toStrictEqual(new DocStartError([{ docType: 'prd', error: broken }], ['prfaq']))
  })

  it('reads no started types from an error that is not a start\'s', () => {
    expect([startedSoFar(new Error('x')), startedSoFar(null)]).toStrictEqual([[], []])
  })
})
