/**
 * The PRD / PR-FAQ wizard's starts (7.223.00). Each selected type is its own job request, so
 * one can be refused while the other starts. Each request is settled on its own: a refused
 * one is reported with its reason, a started one keeps its job (it runs), and a retry from
 * the wizard asks only for the types it saw refused, never again for one it saw start.
 */
import type { DocType } from '../../api/types'

/** One refused start: its type and why (the request's error). */
export interface DocStartFailure {
  readonly docType: DocType
  readonly error: unknown
}

/** One request's outcome: its type and the start's result, or its type and why it was refused. */
type Settled<R> = { readonly docType: DocType; readonly value: R }
  | { readonly docType: DocType; readonly error: unknown; readonly refused: true }

/** A start where at least one type was refused; `started` holds every type started so far. */
export class DocStartError extends Error {
  readonly failures: readonly DocStartFailure[]
  readonly started: readonly DocType[]

  constructor(failures: readonly DocStartFailure[], started: readonly DocType[]) {
    super(`not started: ${failures.map((failure) => failure.docType).join(', ')}`)
    this.name = 'DocStartError'
    this.failures = failures
    this.started = started
  }
}

/** The types an earlier attempt already started (none unless `error` is a DocStartError). */
export function startedSoFar(error: unknown): readonly DocType[] {
  return error instanceof DocStartError ? error.started : []
}

/**
 * Starts each selected type not in `alreadyStarted`, all at once, and waits for every one.
 * Resolves with the new starts' results when none was refused; otherwise throws a
 * DocStartError naming each refusal, with `alreadyStarted` and this attempt's starts.
 */
export async function startDocuments<R>(
  selected: readonly DocType[],
  alreadyStarted: readonly DocType[],
  start: (docType: DocType) => Promise<R>,
): Promise<R[]> {
  const pending = selected.filter((docType) => !alreadyStarted.includes(docType))
  // Each request settles on its own: its refusal, or a throw before it sends anything, is caught as that type's
  // outcome, so none can reject and every one is waited for (Promise.allSettled's semantics, each type kept).
  const outcomes = await Promise.all(pending.map(async (docType): Promise<Settled<R>> => {
    try {
      return { docType, value: await start(docType) }
    } catch (error: unknown) {
      return { docType, error, refused: true }
    }
  }))
  const failures = outcomes.flatMap((each) => ('refused' in each ? [{ docType: each.docType, error: each.error }] : []))
  const started = [...alreadyStarted, ...outcomes.flatMap((each) => ('refused' in each ? [] : [each.docType]))]
  if (failures.length > 0) throw new DocStartError(failures, started)
  return outcomes.flatMap((each) => ('refused' in each ? [] : [each.value]))
}
