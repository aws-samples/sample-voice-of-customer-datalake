/**
 * The document canvas (Projects › a project › Documents, 6.05): one prose document on its page, edited in place.
 * Every locator comes from the app's own roles and English strings (public/locales/en/projectDetail.json `canvas`,
 * components.json `documentComments`, `reviewShare`, `unsavedChanges`), so a renamed label fails loudly here.
 *
 * - the canvas: a `textbox` named by the document's title (CanvasEditor, contenteditable);
 * - the page's action bar: the group "Document actions" with its menu bar (the group "Document menus": the
 *   "Document" menu — Save, Rename, Share for review, Copy, Download as Markdown, Print or save as PDF, Include open
 *   comments, Download as TXT, Copy to Kiro, History, Delete document — then Edit, Format, Insert, View), the save
 *   status (`role=status`), Discard, Save and Full screen (the focus view, `/projects/<id>/documents/<docId>/focus`);
 * - the outline: the navigation "Contents"; the floating format bar: the toolbar "Text formatting"; the "/" menu: the
 *   listbox "Blocks".
 */
import { expect, type Locator, type Page, type Response } from '@playwright/test'
import { apiCall, stringField } from './api'
import { escapeRegExp, isApi, site } from './fixtures'
import { isRecord } from './guards'

/** projectDetail.json canvas.actions.status / documentModal.conflict, components.json unsavedChanges.title. */
export const CANVAS_TEXT = {
  unsaved: 'Unsaved changes',
  saving: 'Saving…',
  conflict: 'Someone saved a newer version of this document meanwhile.',
  loadLatest: 'Load the latest',
  saveAnyway: 'Save mine anyway',
  guard: 'Unsaved changes',
} as const

/** `Saved · v<n> · <when>` (canvas.actions.status.saved with documents.versions.label). */
export const savedAt = (version: number): RegExp => new RegExp(`^Saved · v${version} · `)

/** The PUT a canvas save sends (`PUT /projects/{id}/documents/{doc}`). */
export const DOCUMENT_PUT = /\/projects\/[^/]+\/documents\/[^/]+$/

/** The canvas of the document titled `title` (its accessible name is the title). */
export const canvasOf = (page: Page, title: string): Locator => page.getByRole('textbox', { name: title, exact: true })

export const actionsBar = (page: Page): Locator => page.getByRole('group', { name: 'Document actions', exact: true })

/** The bar's save status (`canvas-save-status`). Not the bar's `status` role: since 7.46.00 its toolbar holds a second,
 *  the screen reader's note of a running review, and two matches failed every check on it (7.627.00). */
export const saveStatus = (page: Page): Locator => actionsBar(page).getByTestId('canvas-save-status')

export const barButton = (page: Page, name: string): Locator => actionsBar(page).getByRole('button', { name, exact: true })

/** The name of the page's first menu, "Document" (DocumentMenu; "File" before 7.38.00), and of its button in the bar. */
export const DOCUMENT_MENU = 'Document'

/** The page's "Document" menu (DocumentMenu) and its button in the bar. */
export const fileMenu = (page: Page): Locator => page.getByRole('menu', { name: DOCUMENT_MENU, exact: true })

/** Opens the Document menu (unless open) and returns its item `name` (a menuitem, or the "Include open comments" checkbox). */
export async function fileMenuItem(page: Page, name: string): Promise<Locator> {
  if (await fileMenu(page).count() === 0) await barButton(page, DOCUMENT_MENU).click()
  await expect(fileMenu(page)).toBeVisible()
  return fileMenu(page).getByRole('menuitem', { name, exact: true }).or(fileMenu(page).getByRole('menuitemcheckbox', { name, exact: true }))
}

export const formatBar = (page: Page): Locator => page.getByRole('toolbar', { name: 'Text formatting', exact: true })

/** The Documents tab's list row of `title` (a button whose name ends with the title). */
export const documentRow = (page: Page, title: string): Locator =>
  page.getByRole('button', { name: new RegExp(`${escapeRegExp(title)}$`) }).first()

export const documentsPath = (projectId: string): string => `/projects/${encodeURIComponent(projectId)}/documents`

/**
 * Below 1280 px the list is a strip holding one section (PR/FAQ, PRD, Prototypes, Documents) under this row of section
 * buttons (projectDetail.json documents.sections.label); from 1280 px every section is open and the row is hidden.
 */
export const documentSectionButtons = (page: Page): Locator => page.getByRole('group', { name: 'Document sections', exact: true })

/** The list row of `title`, once on screen: below 1280 px its section is opened first, from the row of section buttons. */
export async function revealDocumentRow(page: Page, title: string): Promise<Locator> {
  const row = documentRow(page, title)
  const picker = documentSectionButtons(page)
  await expect(row.or(picker).first()).toBeVisible({ timeout: 20_000 })
  const shown = (): Promise<boolean> => row.waitFor({ state: 'visible', timeout: 1500 }).then(() => true, () => false)
  if (await row.isVisible()) return row
  const sections = picker.getByRole('button')
  for (let index = 0; index < await sections.count(); index += 1) {
    await sections.nth(index).click()
    if (await shown()) return row
  }
  throw new Error(`no section of the document list holds "${title}"`)
}

/** Opens the Documents tab of `projectId`, selects `title` and waits for its canvas. */
export async function openDocument(page: Page, projectId: string, title: string): Promise<Locator> {
  await page.goto(site(documentsPath(projectId)), { waitUntil: 'domcontentloaded' })
  await (await revealDocumentRow(page, title)).click()
  const canvas = canvasOf(page, title)
  await expect(canvas).toBeVisible({ timeout: 20_000 })
  return canvas
}

/** The page's stored view (usePageView.ts, `voc-document-view`): a person who chose to see Contents (and, `comments`,
 *  the comments panel). A spec that reads the outline or the panel starts as one (7.627.00: without a stored choice the
 *  page has no side section); it is set again at each of the page's loads, before the app reads it. */
export async function asOneWhoChoseContents(page: Page, { comments = false }: { comments?: boolean } = {}): Promise<void> {
  await storedView(page, { comments, outline: true })
}

/** A person who chose to see the comments panel (the rail): a spec that reads its threads starts as one (it starts
 *  closed since 7.46.00, which left those specs stale until 7.627.00). */
export async function asOneWhoChoseComments(page: Page): Promise<void> {
  await storedView(page, { comments: true, outline: false })
}

async function storedView(page: Page, view: { comments: boolean; outline: boolean }): Promise<void> {
  await page.addInitScript((chosen) => {
    localStorage.setItem('voc-document-view', JSON.stringify({ state: { ...chosen, fullWidth: true }, version: 1 }))
  }, view)
}

/** Creates a document through the API (`POST /projects/{id}/documents`) and returns its id. */
export async function createDocument(projectId: string, fields: { title: string; content: string; document_type?: 'prfaq' | 'prd' }): Promise<string> {
  const created = await apiCall('admin', 'POST', `/projects/${encodeURIComponent(projectId)}/documents`, fields)
  // The API answers `{success, document}`; the mock also echoes a top-level `document_id`.
  const body = isRecord(created.body) ? created.body : {}
  const doc = isRecord(body['document']) ? body['document'] : undefined
  const id = stringField(doc, 'document_id') ?? stringField(body, 'document_id') ?? ''
  if (created.status >= 300 || id === '') throw new Error(`POST /projects/${projectId}/documents -> ${created.status}`)
  return id
}

/** The stored document `documentId` of `projectId` (`GET /projects/{id}`), if listed. */
export async function storedDocument(projectId: string, documentId: string): Promise<Record<string, unknown> | undefined> {
  const res = await apiCall('admin', 'GET', `/projects/${encodeURIComponent(projectId)}`)
  const documents = isRecord(res.body) && Array.isArray(res.body['documents']) ? res.body['documents'] : []
  return documents.filter(isRecord).find((d) => d['document_id'] === documentId)
}

/**
 * Puts the caret at the end of the canvas' last text, as a click there would (the editor follows the document's
 * selection; focusing alone leaves the caret at the start).
 */
export async function caretAtEnd(canvas: Locator): Promise<void> {
  await canvas.focus()
  await canvas.evaluate((root) => {
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT)
    let last: Node | null = null
    for (let node = walker.nextNode(); node !== null; node = walker.nextNode()) if ((node.textContent ?? '') !== '') last = node
    if (last === null) throw new Error('the canvas has no text')
    const range = document.createRange()
    range.setStart(last, last.textContent?.length ?? 0)
    range.collapse(true)
    const selection = window.getSelection()
    selection?.removeAllRanges()
    selection?.addRange(range)
  })
}

/**
 * Selects the first occurrence of `text` inside the canvas, as a reader's drag would (a DOM range; the editor follows
 * the document's selection). The text must sit inside one text node (one run of the same marks).
 */
/**
 * `text` selected in the canvas with the format bar shown for it. The bar loads after the text (as the block grip
 * does) and, a bubble menu, asks whether to show only when the editor's selection changes: a selection made before it
 * is there is collapsed and made again, until it shows (at most 10 s) (7.627.00: one selection alone failed the
 * comments case now and then, and the same range set again changes nothing the editor sees).
 */
export async function selectForFormatBar(page: Page, canvas: Locator, text: string): Promise<void> {
  await expect(async () => {
    await canvas.evaluate(() => {
      const selection = window.getSelection()
      if (selection !== null && selection.rangeCount > 0) selection.collapseToStart()
    })
    await page.waitForTimeout(50)
    await selectInCanvas(canvas, text)
    await expect(formatBar(page)).toBeVisible({ timeout: 1_000 })
  }).toPass({ timeout: 10_000 })
}

async function selectInCanvas(canvas: Locator, text: string): Promise<void> {
  await canvas.focus()
  await canvas.evaluate((root, needle) => {
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT)
    for (let node = walker.nextNode(); node !== null; node = walker.nextNode()) {
      const at = node.textContent?.indexOf(needle) ?? -1
      if (at < 0) continue
      const range = document.createRange()
      range.setStart(node, at)
      range.setEnd(node, at + needle.length)
      const selection = window.getSelection()
      selection?.removeAllRanges()
      selection?.addRange(range)
      return
    }
    throw new Error(`"${needle}" is not in the canvas`)
  }, text)
}

/** The block handle's grip (canvas.editor.handle.label): it shows beside the block the pointer is over. */
export const blockGrip = (page: Page): Locator =>
  page.getByRole('button', { name: 'Drag to move the block, or click for its menu', exact: true })

/** The text of each top-level block of the canvas, in order. */
export const blockTexts = (canvas: Locator): Promise<string[]> =>
  canvas.evaluate((root) => [...root.children].map((block) => block.textContent ?? ''))

/**
 * Drags the block `from` by its handle and drops it at the end of the block `to`, with the mouse as a person would:
 * hover the block (its grip appears), press on the grip, move in steps, release over the end of the target's text.
 */
export async function dragBlock(page: Page, from: Locator, to: Locator): Promise<void> {
  const grip = blockGrip(page)
  // The grip loads after the text (BlockHandle.tsx): a hover before it is there is moved again, as a person would,
  // until it shows (at most 10 s) (7.627.00: one hover alone failed the case now and then).
  await expect(async () => {
    await page.mouse.move(0, 0)
    await from.hover()
    await expect(grip).toBeVisible({ timeout: 1_000 })
  }).toPass({ timeout: 10_000 })
  const start = await grip.boundingBox()
  if (start === null) throw new Error('the grip has no box')
  await page.mouse.move(start.x + start.width / 2, start.y + start.height / 2)
  await page.mouse.down()
  const target = await to.boundingBox()
  if (target === null) throw new Error('the drop target has no box')
  await page.mouse.move(target.x + target.width - 4, target.y + target.height / 2, { steps: 12 })
  await page.mouse.up()
}

/** projectDetail.json canvas.revise and documents.json toolbar.aiRewrite: the toolbar's "Rewrite from comments" (it
 *  was the rail's "Revise from comments" before 7.46.00) and what it answers. */
export const REVISE_TEXT = {
  button: 'Rewrite from comments',
  noThreads: 'Reply to a comment or resolve it first.',
  proposal: 'Suggested changes',
  recommendations: 'Recommendations from the comments',
  reviewAgain: 'Ask personas to review again',
} as const

/**
 * Personas offered a review again after a revision is saved (since 7.46.00 the toolbar's Persona review says so in its
 * tooltip, its description, not a button of the rail's; on a narrow page Persona review is in More tools).
 */
export async function expectReviewAgainOffered(page: Page): Promise<void> {
  const personaReview = barButton(page, 'Persona review')
  if (await personaReview.isVisible()) {
    await expect(personaReview).toHaveAccessibleDescription(REVISE_TEXT.reviewAgain)
    return
  }
  await barButton(page, 'More tools').click()
  await expect(page.getByRole('menuitem', { name: 'Persona review', exact: true })).toBeVisible()
  await page.keyboard.press('Escape')
}

/**
 * The page's Rewrite from comments (since 7.46.00 the toolbar's, not the rail's): its button, or on a narrow page,
 * where it overflows, its entry in the toolbar's More tools menu (opened). Unavailable, its description says why.
 */
export async function rewriteFromComments(page: Page): Promise<Locator> {
  const button = barButton(page, REVISE_TEXT.button)
  if (await button.isVisible()) return button
  await barButton(page, 'More tools').click()
  return page.getByRole('menuitem', { name: REVISE_TEXT.button, exact: true })
}

/** `Addressed in v<n>` (canvas.revise.addressedIn), a thread's badge. */
export const addressedIn = (version: number): string => `Addressed in v${version}`

/** The outcome's region above the canvas, by its heading (`Suggested changes`, `Revised from 1 comment as v2`, …). */
export const revisePanel = (page: Page, name: string | RegExp): Locator => page.getByRole('region', { name, exact: typeof name === 'string' })

/** Files a comment on `documentId` through the team route, quoting `exact` (null: the whole document); its id. */
export async function addComment(projectId: string, documentId: string, text: string, exact: string | null): Promise<string> {
  const anchor = exact === null ? {} : { anchor: { exact, prefix: '', suffix: '', heading: '' } }
  const res = await apiCall('admin', 'POST', `/projects/${encodeURIComponent(projectId)}/documents/${encodeURIComponent(documentId)}/comments`, { text, ...anchor })
  const thread = isRecord(res.body) && isRecord(res.body['thread']) ? res.body['thread'] : undefined
  const id = stringField(thread, 'comment_id') ?? ''
  if (res.status >= 300 || id === '') throw new Error(`POST …/comments -> ${res.status}`)
  return id
}

/** Clicks Save in the action bar and returns the PUT's response. */
export async function clickSave(page: Page): Promise<Response> {
  const saved = page.waitForResponse((res) => isApi(res, 'PUT', DOCUMENT_PUT))
  await barButton(page, 'Save').click()
  return saved
}

/**
 * Replaces the canvas text with `text` (select all, type) and waits for "Unsaved changes". Select all is the
 * platform's (`ControlOrMeta`: Cmd+A on macOS, Ctrl+A elsewhere): the Tiptap canvas (8.00.00) binds ProseMirror's
 * Mod-a, so Ctrl+A on a macOS runner only moved the caret and the text was typed in front of the old.
 */
export async function replaceCanvasText(page: Page, canvas: Locator, text: string): Promise<void> {
  await canvas.focus()
  await canvas.press('ControlOrMeta+a')
  await page.keyboard.type(text)
  await expect(saveStatus(page)).toHaveText(CANVAS_TEXT.unsaved)
}
