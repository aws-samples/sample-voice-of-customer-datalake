/**
 * @fileoverview Leaving `/board` for the app's own page of a workspace (`/workspace/<slug>/feature-requests/…`): a full
 * page load in place of this address, because the router's workspace basename is fixed when the page loads
 * (workspace/workspacePath.ts), and Back never lands on the `/board` address again. Its own module so tests can
 * observe the navigation without replacing `window.location`.
 *
 * @module pages/Board/openAppPage
 */
export function openAppPage(url: string): void {
  window.location.replace(url)
}
