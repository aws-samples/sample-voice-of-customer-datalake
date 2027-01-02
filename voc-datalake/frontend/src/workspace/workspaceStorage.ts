/**
 * @fileoverview The browser-saved state of a workspace (docs/multi-workspace.md, Phases): the name a persisted
 * store saves under in this page load, and forgetting every workspace's records.
 *
 * Inside a workspace a store's record is its own, `<name>:w/{slug}` (`voc-assistant-ui:w/acme`), so a draft, a
 * filter or the conversation in view saved in one workspace never opens in another, and is back on return. Outside
 * one (no `/workspace/` in the address, a deployment without workspaces) the name is unchanged, so nothing changes there.
 *
 * The slug, not the id: the stores hydrate when their modules load, before the gate has read the caller's
 * workspaces, and the address is all that is known then. A slug is unique and fixed when the workspace is made
 * (decision 15), and switching workspaces is a full page load (workspacePath.ts), so a page load's stores belong
 * to one workspace for as long as they live. A `/workspace/…` address no workspace can have keeps the plain name: the gate
 * shows not-found there and opens no page.
 *
 * A page load holds only its own workspace's stores, so sign-out and an expired session drop the other
 * workspaces' records from the browser here ({@link forgetWorkspaceStores}), and so does another tab's sign-out
 * (services/crossTabSignOut.ts).
 *
 * @module workspace/workspaceStorage
 */
import { currentWorkspace } from './currentWorkspace'
import { PAGE_WORKSPACE } from './workspacePath'

/** The persisted stores saved per workspace (assistant/store/assistantStore.ts, store/manualImportStore.ts, store/configStore.ts,
 * and since 7.51.00 the run workspace's layouts, in sessionStorage: pages/Agents/RunWorkspace/agentGridModel.ts). */
const WORKSPACE_STORES = ['voc-assistant-ui', 'voc-manual-import', 'voc-config', 'voc-run-workspace'] as const
type WorkspaceStore = (typeof WORKSPACE_STORES)[number]

/** The persisted store `name` as this page load saves it: per workspace inside one, else `name` itself. */
export function workspaceStorageName(name: WorkspaceStore): string {
  return PAGE_WORKSPACE.kind === 'slug' ? `${name}:w/${PAGE_WORKSPACE.slug}` : name
}

/**
 * `key` as the current workspace's own record (`<key>:<workspace id>`, `voc-memory-imports:ws_01J…`), or `key` itself
 * outside every workspace (8.00.00): for a record read and written at runtime, under the workspace gate, rather than
 * when a store's module loads (Memory's import list, pages/Memory/importHistory.ts; the onboarding cache,
 * pages/Home/onboarding/useOnboardingPreference.ts). Keyed by the id, which no later workspace ever takes, so what one
 * workspace saved never opens in another, even one that later takes its slug.
 */
export function currentWorkspaceRecordKey(key: string): string {
  const workspace = currentWorkspace()
  return workspace === null ? key : `${key}:${workspace.id}`
}

/**
 * The persisted store `name` as this page load saves it for the signed-in user `sub` (`voc-config:u/{sub}`, inside a
 * workspace `voc-config:w/acme:u/{sub}`; since 8.00.00, store/configStore.ts), so a second person on the same browser
 * never reads or changes the first one's. Signed out (`''`) it is {@link workspaceStorageName}'s.
 */
export function userStorageName(name: WorkspaceStore, sub: string): string {
  const base = workspaceStorageName(name)
  return sub === '' ? base : `${base}:u/${sub}`
}

/** The user a record's key names (`…:u/{sub}`), `''` for a record of no user. */
function recordUser(key: string): string {
  const at = key.lastIndexOf(':u/')
  return at < 0 ? '' : key.slice(at + 3)
}

/** Whether `key` is a workspace's own record of the store `name` (`voc-config:w/acme`, `voc-config:w/acme:u/{sub}`). */
const isWorkspaceRecord = (name: string, key: string) => key.startsWith(`${name}:w/`)

/** Whether `key` is a record of the store `name` outside workspaces: the plain one or a user's (`voc-config:u/{sub}`). */
const isPlainRecord = (name: string, key: string) => key === name || key.startsWith(`${name}:u/`)

/** Remove every key of `storage` that `matches`; a storage that is blocked holds nothing to remove. */
function removeMatching(storage: () => Storage, matches: (key: string) => boolean): void {
  try {
    const store = storage()
    const keys = Array.from({ length: store.length }, (_, index) => store.key(index))
    for (const key of keys) if (key !== null && matches(key)) store.removeItem(key)
  } catch {
    // Storage blocked (a privacy mode): nothing was saved there.
  }
}

const BROWSER_STORAGES: ReadonlyArray<() => Storage> = [() => window.localStorage, () => window.sessionStorage]

const ASSISTANT_STORE: WorkspaceStore = 'voc-assistant-ui'

/**
 * Forget every workspace's record of the stores, in localStorage and sessionStorage (sign-out, an expired
 * session): the next person on this browser finds no workspace's conversation in view, draft or filters. The
 * assistant's deployment-wide record goes too: before 6.15.00 the session's end reset it, and inside a workspace that
 * reset now writes the workspace's record instead. The plain draft and filters keep their old handling (kept).
 */
export function forgetWorkspaceStores(): void {
  for (const storage of BROWSER_STORAGES) {
    removeMatching(storage, (key) => key === ASSISTANT_STORE
      || WORKSPACE_STORES.some((name) => isWorkspaceRecord(name, key)))
  }
}

/**
 * Forget the workspace `slug`'s own records of the stores, in localStorage and sessionStorage: a workspace its
 * admin has just deleted leaves no conversation in view, draft or filters in this browser for a workspace that later
 * takes its slug.
 */
export function forgetWorkspaceRecords(slug: string): void {
  const records = WORKSPACE_STORES.map((name) => `${name}:w/${slug}`)
  for (const storage of BROWSER_STORAGES) {
    removeMatching(storage, (key) => records.some((record) => key === record || key.startsWith(`${record}:u/`)))
  }
}

/**
 * Forget every record of the store `name` but `own`, this page load's own (the plain one and every workspace's):
 * "Reset local settings" resets this browser's config, in every workspace, not only the one in view. Another user's
 * records (`…:u/{sub}` of a sub that is not `own`'s) are theirs and kept.
 */
export function forgetOtherRecords(name: WorkspaceStore, own: string = workspaceStorageName(name)): void {
  const owner = recordUser(own)
  for (const storage of BROWSER_STORAGES) {
    removeMatching(storage, (key) => key !== own
      && (isPlainRecord(name, key) || isWorkspaceRecord(name, key))
      && (recordUser(key) === '' || recordUser(key) === owner))
  }
}
