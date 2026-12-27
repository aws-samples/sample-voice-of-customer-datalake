/**
 * @fileoverview svgToPng with the browser's own objects (its default dependencies): the file read as
 * text, an <img> loading the `data:` URL, a 2d canvas cleared then painted at the target size and read
 * back with `toBlob('image/png')`. jsdom has no canvas and no `decode()`, so the prototypes those calls
 * reach are swapped for recorders and put back after each test.
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import { isSvgConversionError, svgToPng } from './svgToPng'

const restores: Array<() => void> = []

/** Replace `target[name]` for one test; the descriptor it had (or none) comes back in afterEach. */
function swap(target: object, name: string, value: unknown): void {
  const original = Object.getOwnPropertyDescriptor(target, name)
  Object.defineProperty(target, name, { configurable: true, writable: true, value })
  restores.push(() => {
    if (original === undefined) Reflect.deleteProperty(target, name)
    else Object.defineProperty(target, name, original)
  })
}

interface BrowserRecord {
  readonly loaded: string[]
  readonly painted: unknown[][]
  readonly cleared: unknown[][]
  readonly canvases: number[][]
}

/** The browser objects svgToPng meets: decodes succeed, a 2d context (or none), toBlob answering `blob`. */
function browser(options: { context?: boolean; blob?: Blob | null } = {}): BrowserRecord {
  const record: BrowserRecord = { loaded: [], painted: [], cleared: [], canvases: [] }
  swap(HTMLImageElement.prototype, 'decode', function decode(this: HTMLImageElement) {
    record.loaded.push(this.src)
    return Promise.resolve()
  })
  const context = {
    clearRect: (...args: unknown[]) => { record.cleared.push(args) },
    drawImage: (...args: unknown[]) => { record.painted.push(args) },
  }
  swap(HTMLCanvasElement.prototype, 'getContext', () => (options.context === false ? null : context))
  const blob = options.blob === undefined ? new Blob(['png-bytes'], { type: 'image/png' }) : options.blob
  swap(HTMLCanvasElement.prototype, 'toBlob', function toBlob(this: HTMLCanvasElement, done: (made: Blob | null) => void) {
    record.canvases.push([this.width, this.height])
    done(blob)
  })
  return record
}

const wideLogo = () => new File(['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 100"/>'], 'Example Air.svg', { type: 'image/svg+xml' })

/** The conversion's failure reason, or 'converted' / 'other' when it did not fail with one. */
function failureReason(promise: Promise<File>): Promise<string> {
  return promise.then(() => 'converted', (error: unknown) => (isSvgConversionError(error) ? error.reason : 'other'))
}

afterEach(() => {
  for (const restore of restores.splice(0).reverse()) restore()
})

describe('svgToPng in the browser', () => {
  it('hands back a PNG file named after the SVG', async () => {
    browser()
    const png = await svgToPng(wideLogo())
    expect([png.name, png.type, png.size]).toStrictEqual(['Example Air.png', 'image/png', 9])
  })

  it('loads the SVG through an image from a data: URL', async () => {
    const record = browser()
    await svgToPng(wideLogo())
    expect(record.loaded).toHaveLength(1)
    expect(record.loaded[0]?.startsWith('data:image/svg+xml;base64,')).toBe(true)
  })

  it('clears a canvas sized from the viewBox, then paints the image across it', async () => {
    const record = browser()
    await svgToPng(wideLogo())
    expect(record.canvases).toStrictEqual([[1024, 512]])
    expect(record.cleared).toStrictEqual([[0, 0, 1024, 512]])
    expect(record.painted).toStrictEqual([[expect.any(HTMLImageElement), 0, 0, 1024, 512]])
  })

  it.each([
    ['a canvas without a 2d context', { context: false }],
    ['a canvas that yields no PNG', { blob: null }],
  ])('reports %s as not converted', async (_label, options) => {
    browser(options)
    expect(await failureReason(svgToPng(wideLogo()))).toBe('not_converted')
  })
})
