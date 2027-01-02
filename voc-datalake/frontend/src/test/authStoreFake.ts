/**
 * @fileoverview A `useAuthStore` stand-in over a spec's own auth state, for the specs that fake the signed-in user
 * instead of setting the real store: the hook (with or without a selector), and the parts app modules call outside
 * React, `getState` and `subscribe` (since 8.00.00 store/configStore.ts reads the signed-in `sub` and follows sign-ins
 * at import). `subscribe` never calls back: nothing in such a spec signs in or out.
 */

export function fakeAuthStore<S>(read: () => S) {
  const useFakeAuthStore = (selector?: (state: S) => unknown) => (selector === undefined ? read() : selector(read()))
  return Object.assign(useFakeAuthStore, { getState: read, subscribe: () => () => {} })
}
