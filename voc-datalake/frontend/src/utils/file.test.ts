/**
 * @fileoverview File sizes read in the app language: bytes grouped, KB / MB with
 * one decimal and the locale's decimal mark, and a large file in MB rather than
 * thousands of KB. Plus the safe filename an export is saved under, and the
 * download itself: one blob, one anchor click, the object URL released after.
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import { downloadFile, formatFileSize, sanitizeFilename } from './file'

/**
 * The blob the last `URL.createObjectURL` call was given (setup.ts makes it a mock). Read through `Reflect.get`, as
 * test/originals.ts reads a method, so the method is never detached from `URL` (the `unbound-method` rule).
 */
function lastObjectUrlBlob(): Blob {
  const createObjectURL: unknown = Reflect.get(URL, 'createObjectURL')
  if (!vi.isMockFunction(createObjectURL)) throw new TypeError('URL.createObjectURL is not the mock setup.ts installs')
  const made: unknown = createObjectURL.mock.calls.at(-1)?.[0]
  if (!(made instanceof Blob)) throw new TypeError('no blob was handed to URL.createObjectURL')
  return made
}

interface AnchorClick { href: string; download: string }

/** Records each anchor click's target instead of navigating. */
function recordAnchorClicks(): AnchorClick[] {
  const clicks: AnchorClick[] = []
  vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function clicked(this: HTMLAnchorElement) {
    clicks.push({ href: this.href, download: this.download })
  })
  return clicks
}

afterEach(() => {
  vi.restoreAllMocks()
})

describe('formatFileSize', () => {
  it.each([
    [512, '512 B'],
    [2048, '2.0 KB'],
    [2 * 1024 * 1024, '2.0 MB'],
    [1536 * 1024, '1.5 MB'],
  ])('writes %i bytes as %s in English', (bytes, expected) => {
    expect(formatFileSize(bytes, 'en')).toBe(expected)
  })

  it('uses the decimal comma in Polish', () => {
    expect(formatFileSize(1536 * 1024, 'pl')).toBe('1,5 MB')
    expect(formatFileSize(1536, 'pl')).toBe('1,5 KB')
  })
})

describe('sanitizeFilename', () => {
  it.each([
    ['Example Air Q3 report', 'Example_Air_Q3_report'],
    ['résumé/2026.md', 'r_sum__2026_md'],
    ['ABCxyz019', 'ABCxyz019'],
    ['', ''],
  ])('saves %j as %j', (name, expected) => {
    expect(sanitizeFilename(name)).toBe(expected)
  })
})

describe('downloadFile', () => {
  it('clicks one anchor that saves the object URL under the given name', () => {
    const clicks = recordAnchorClicks()
    downloadFile('id,text\n1,Late bag', 'feedback.csv', 'text/csv')
    expect(clicks).toStrictEqual([{ href: 'blob:mock-url', download: 'feedback.csv' }])
  })

  it('hands the content over as a blob of the given type', async () => {
    recordAnchorClicks()
    downloadFile('{"ok":true}', 'export.json', 'application/json')
    const blob = lastObjectUrlBlob()
    expect(blob.type).toBe('application/json')
    expect(await blob.text()).toBe('{"ok":true}')
  })

  it('releases the object URL once the download started', () => {
    recordAnchorClicks()
    downloadFile('text', 'notes.txt', 'text/plain')
    expect(URL.revokeObjectURL).toHaveBeenCalledWith('blob:mock-url')
  })
})
