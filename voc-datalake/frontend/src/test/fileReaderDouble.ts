/**
 * @fileoverview A `FileReader` double for a spec: jsdom's own reader always succeeds, so a read that fails, or a load
 * that answers no data URL, needs this. Install it with `vi.stubGlobal('FileReader', readerThat(...))` and undo it
 * with `vi.unstubAllGlobals()`.
 *
 * @module test/fileReaderDouble
 */

/** How the double ends a read: its error event, or a load whose result is no string (so no data URL). */
export type ReaderEnding = 'error' | 'buffer'

/** A `FileReader` double that ends every `readAsDataURL` the way `finish` says, on the next microtask. */
export function readerThat(finish: ReaderEnding) {
  return class {
    onerror: (() => void) | null = null
    onload: (() => void) | null = null
    /** Never a string: a load answers no data URL. */
    result: ArrayBuffer = new ArrayBuffer(1)

    readAsDataURL(): void {
      queueMicrotask(() => {
        const handler = finish === 'error' ? this.onerror : this.onload
        handler?.()
      })
    }
  }
}
