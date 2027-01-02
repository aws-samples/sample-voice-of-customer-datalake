/**
 * Participants fixtures through the API (docs/participants.md, `voc-engagement-api`):
 * e2e lists and people a spec needs on the page, and the reads that prove them gone.
 *
 * Lists and people are not ledger kinds (lib/ledger.ts `ENTITY_KINDS`), so the spec
 * that makes one deletes it itself (`deleteListAs` / `erasePersonAs`) and proves it with
 * a GET (404). Every create is `${RUN_PREFIX}…`; a person's address is
 * `e2e-<run id>-<what>@example.com` (a reserved domain, never a real mailbox).
 */
import { apiCall, listOf, stringField, type ApiCallOptions } from './api'
import { RUN_ID } from './env'
import { isRecord } from './guards'

/** The address the suite gives the person called `what` in this run (example.com: no mailbox behind it). */
export const e2eEmail = (what: string): string => `e2e-${RUN_ID}-${what}@example.com`

/** What `GET /participants/settings` says, reduced to what the specs branch on. */
export interface EngagementSettings {
  readonly emailEnabled: boolean
  /** Can an @example.com address become a person (a company domain, or external people allowed)? */
  readonly exampleAllowed: boolean
}

export async function readEngagementSettings(): Promise<EngagementSettings> {
  const answer = await apiCall('admin', 'GET', '/participants/settings')
  if (answer.status !== 200 || !isRecord(answer.body)) throw new Error(`GET /participants/settings -> ${answer.status}`)
  const settings = isRecord(answer.body['settings']) ? answer.body['settings'] : {}
  const domains = Array.isArray(settings['company_domains']) ? settings['company_domains'] : []
  return {
    emailEnabled: answer.body['email_enabled'] === true,
    // Exact element equality over the domain LIST (not a substring test on a URL or address).
    exampleAllowed: settings['allow_external_people'] === true || domains.some((domain) => domain === 'example.com'),
  }
}

/** The lists `GET /participants/lists` answers. */
export async function readLists(): Promise<Array<Record<string, unknown>>> {
  return listOf((await apiCall('admin', 'GET', '/participants/lists')).body, 'lists')
}

/** The id of the list called exactly `name`, if it exists. */
export async function listIdNamed(name: string): Promise<string | undefined> {
  return stringField((await readLists()).find((list) => list['name'] === name), 'list_id')
}

/** Creates a custom list as the admin; throws unless the API made it. */
export async function createList(name: string): Promise<string> {
  const created = await apiCall('admin', 'POST', '/participants/lists', { name, kind: 'custom', description: 'Created by the e2e suite.' })
  const list = isRecord(created.body) && isRecord(created.body['list']) ? created.body['list'] : undefined
  const id = stringField(list, 'list_id')
  if (created.status >= 300 || id === undefined) throw new Error(`POST /participants/lists -> ${created.status}`)
  return id
}

/** Adds one new person to a list; their person id (throws when the address was refused). */
export async function addPersonToList(listId: string, email: string, name: string): Promise<string> {
  const added = await apiCall('admin', 'POST', `/participants/lists/${encodeURIComponent(listId)}/members`, { people: [{ email, name }] })
  if (added.status >= 300 || listOf(added.body, 'rejected').length > 0) throw new Error(`POST …/members -> ${added.status}, address refused`)
  const id = await personIdByEmail(email)
  if (id === undefined) throw new Error(`added ${email}, but the people search does not find it`)
  return id
}

/** The person id the people search answers for exactly this address. */
export async function personIdByEmail(email: string): Promise<string | undefined> {
  const people = listOf((await apiCall('admin', 'GET', `/participants/people?q=${encodeURIComponent(email)}`)).body, 'people')
  return stringField(people.find((person) => person['email'] === email), 'person_id')
}

/**
 * `GET /participants/lists/{id}` status (404 = gone). `options.expect: [404]` from a caller proving a delete, so the
 * log sweep counts that 404 as expected; an existence check passes none.
 */
export async function listStatus(listId: string, options: ApiCallOptions = {}): Promise<number> {
  return (await apiCall('admin', 'GET', `/participants/lists/${encodeURIComponent(listId)}`, undefined, options)).status
}

/** `GET /participants/people/{id}` status (404 = gone); `options` as for `listStatus`. */
export async function personStatus(personId: string, options: ApiCallOptions = {}): Promise<number> {
  return (await apiCall('admin', 'GET', `/participants/people/${encodeURIComponent(personId)}`, undefined, options)).status
}

/** What a GET after a delete is meant to answer. */
export const GONE: ApiCallOptions = { expect: [404] }

/** Admin cleanup: deletes the list when it still exists; returns the GET status after (404 expected). */
export async function deleteListAs(listId: string): Promise<number> {
  if (await listStatus(listId) === 200) await apiCall('admin', 'DELETE', `/participants/lists/${encodeURIComponent(listId)}`)
  return listStatus(listId, GONE)
}

/**
 * The legal basis the suite gives every erasure it makes (6.00.00: `DELETE /participants/people/{id}` and the erase
 * dialog require one). No email, phone or name: the server refuses personal data in a basis.
 */
export const E2E_LEGAL_BASIS = 'E2E test data cleanup (automated suite)'

/** How long `erasePersonAs` waits out a running erasure, and how often it asks again. */
export const ERASURE_BUSY_WAIT_MS = 150_000
const ERASURE_BUSY_POLL_MS = 3_000

/**
 * Whether a person's DELETE was refused because an erasure already runs in the scope: 8.00.00 starts a boards erasure
 * for each person erased by id, under a workspace's one-live-erasure lock, so the next erase within seconds answers 409
 * "An erasure is already running in this workspace" and changes nothing (docs/participants.md).
 */
function erasureRunning(status: number, body: unknown): boolean {
  if (status !== 409 || !isRecord(body)) return false
  return /erasure is already running/i.test(String(body['error'] ?? body['message'] ?? ''))
}

/**
 * Admin cleanup: erases the person when they still exist, waiting out a running erasure (the documented 409) and
 * asking again; returns the GET status after (404 expected).
 */
export async function erasePersonAs(personId: string): Promise<number> {
  const deadline = Date.now() + ERASURE_BUSY_WAIT_MS
  while (await personStatus(personId) === 200) {
    const erased = await apiCall('admin', 'DELETE', `/participants/people/${encodeURIComponent(personId)}`,
      { legal_basis: E2E_LEGAL_BASIS }, { expect: [409] })
    if (!erasureRunning(erased.status, erased.body) || Date.now() > deadline) break
    await new Promise((resolve) => setTimeout(resolve, ERASURE_BUSY_POLL_MS))
  }
  return personStatus(personId, GONE)
}
