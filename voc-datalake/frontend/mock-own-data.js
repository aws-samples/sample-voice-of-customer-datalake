// The dev mock's per-workspace stores: what a workspace holds of its own once its data is split from the
// deployment's (8.00.00, workspaces_handler.py `deployment_shared` false; the mock's switch `ownData`,
// `PUT /__mock/workspaces {"enabled": true, "ownData": true}`, mock-workspaces.js).
//
// While `ownData` is on, a request naming an active workspace (X-Workspace-Id) reads and writes that workspace's
// own store of each kind, which starts empty (a new workspace holds nothing) and lives on the workspace until the
// next switch; a request naming none keeps the deployment's, as before. With `ownData` off every module answers
// from its one store, exactly as it did. The every-tab walk (e2e/tests/workspace-tabs.spec.ts) turns it on, so the
// tabs it marks `scoped` in e2e/lib/workspaceTabs.json are asserted on the mock.
//
// Each module keeps its deployment store and asks for the request's: `ownStore(req, 'scrapers', () => []) ??
// mockScrapers`. A kind is one name per store; two modules never share a name.

import { ownDataWorkspace, ownDataWorkspaces } from './mock-workspaces.js';

/** The workspace's own stores, by kind (on the workspace object, so a new switch starts them afresh). */
function storesOf(workspace) {
  workspace.ownStores ??= new Map();
  return workspace.ownStores;
}

/**
 * The `kind` store of the workspace `req` names while `ownData` is on, made by `seed()` the first time it is asked
 * for; null when the request is the deployment's (no workspace named, or `ownData` off).
 */
export function ownStore(req, kind, seed) {
  // (a handler called from another one, with no request of its own, answers the deployment's)
  const workspace = req === undefined ? null : ownDataWorkspace(req);
  if (workspace === null) return null;
  const stores = storesOf(workspace);
  if (!stores.has(kind)) stores.set(kind, seed());
  return stores.get(kind);
}

/** Whether `req` reads a workspace's own data (`ownData` on and an active workspace named). */
export const readsOwnData = (req) => req !== undefined && ownDataWorkspace(req) !== null;

/**
 * Every workspace's `kind` store made so far, while `ownData` is on (none otherwise): what a public route, which
 * names no workspace (the form widget's config and submit), finds by id, as the server's lookup row routes it.
 */
export function everyOwnStore(kind) {
  return ownDataWorkspaces().flatMap((workspace) => {
    const stores = storesOf(workspace);
    return stores.has(kind) ? [stores.get(kind)] : [];
  });
}
