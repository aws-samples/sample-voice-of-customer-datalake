/**
 * Mock only: proj_1's prototypes served by URL, the kind a deployment shows (a CDN-signed `prototype_url`), which the
 * mock has none of. Every read of the project gives its prototypes a same-origin URL, and that URL serves a small page
 * carrying the real pin widget, so the frame is URL-loaded and same-origin, with Tester pins offered beside it.
 * (Moved from tests/prototype-enlarge.spec.ts in 7.619.00, for tests/prototype-frame-height.spec.ts too.)
 */
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import type { Page } from '@playwright/test'
import { listOf } from './api'
import { apiUrl, siteUrl } from './env'
import { isRecord } from './guards'

export const MOCK_PROJECT = 'proj_1'
const MOCK_PROTOTYPE_PATH = '/e2e-prototype.html'
const HERE = path.dirname(fileURLToPath(import.meta.url))
/** The real pin widget, injected the way shared/prototype_pins.py inject_pin_widget does at build time. */
const PIN_WIDGET = fs.readFileSync(path.resolve(HERE, '../../../lambda/shared/static/prototype-pin-widget.js'), 'utf8')
/** The served page; `designedHeight`: a page that long by its own design (7.627.00), no section sized from the frame. */
const mockPrototypeHtml = (designedHeight?: number): string =>
  '<!doctype html><html><body style="margin:0"><h1>e2e prototype</h1><button id="cta">Start</button>' +
  (designedHeight === undefined ? '' : `<div id="designed" style="height:${String(designedHeight)}px">The rest of the page</div>`) +
  `<script>\n${PIN_WIDGET}\nwindow.VoCPinWidget && window.VoCPinWidget.init({"formId": "pf_0123456789abcdef"});\n</script></body></html>`

export const documentsOf = (body: unknown): Array<Record<string, unknown>> => listOf(body, 'documents')

/** `body` (a project read: `{documents}`) with its prototypes given the mock's same-origin URL. */
function withPrototypeUrl(body: unknown): unknown {
  if (!isRecord(body)) return body
  const documents = documentsOf(body).map((d) => (d['document_type'] === 'prototype' ? { ...d, prototype_url: `${siteUrl()}${MOCK_PROTOTYPE_PATH}`, prototype_format: 'html' } : d))
  return { ...body, documents }
}

/**
 * Mock: every read of the project gives its prototypes a same-origin URL, and
 * that URL serves a small page (the mock has no CDN to sign one). Both reads:
 * `GET /projects/{id}` (project page) and Prioritization's batched
 * `GET /projects?ids=` (`{details: [{project, documents}]}`).
 */
export async function serveMockPrototypeUrl(page: Page, { designedHeight }: { designedHeight?: number } = {}): Promise<void> {
  const api = new URL(apiUrl())
  const isProjectRead = (url: URL) => url.origin === api.origin &&
    (url.pathname === `/projects/${MOCK_PROJECT}` || (url.pathname === '/projects' && url.searchParams.has('ids')))
  await page.route(isProjectRead, async (route) => {
    if (route.request().method() !== 'GET') return route.fallback()
    const response = await route.fetch()
    const body: unknown = await response.json()
    const details = isRecord(body) && Array.isArray(body['details']) ? body['details'] : undefined
    const json = !isRecord(body) || details === undefined ? withPrototypeUrl(body) : { ...body, details: details.map(withPrototypeUrl) }
    await route.fulfill({ response, json })
  })
  await page.route(`${siteUrl()}${MOCK_PROTOTYPE_PATH}*`, (route) => route.fulfill({ status: 200, contentType: 'text/html', body: mockPrototypeHtml(designedHeight) }))
}
