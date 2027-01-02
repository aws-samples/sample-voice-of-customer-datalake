/**
 * The prototype pin widget's size report (7.627.00, the owner's item 3a: a prototype shown at its designed length),
 * loaded from its real source into jsdom: framed, it tells its host the page's height after its ready message and
 * again when the page's height changes; a growth that only follows the frame's own height (a 100vh section) is not
 * told, so the page and the frame never grow each other; at most 50 reports a page load; unframed it tells nothing.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { isRecord } from '../../lib/typeGuards'
import { FORM_ID, fakeChannels, frameBy, installWidgetSandbox, loadWidget } from '../../test/pinWidgetHarness'

installWidgetSandbox()

/** The page's measured height, as the widget reads it. */
const measured = { height: 0 }
const root = document.documentElement
const originalInner = window.innerHeight

/** The window listeners a case's widget added (each case loads its own instance): taken off after the case. */
const added: Array<[string, EventListenerOrEventListenerObject]> = []

beforeEach(() => {
  measured.height = 1800
  Object.defineProperty(root, 'scrollHeight', { configurable: true, get: () => measured.height })
  Object.defineProperty(window, 'innerHeight', { configurable: true, writable: true, value: 612 })
  const add = window.addEventListener.bind(window)
  vi.spyOn(window, 'addEventListener').mockImplementation((type: string, listener: EventListenerOrEventListenerObject) => {
    added.push([type, listener])
    add(type, listener)
  })
})

afterEach(() => {
  vi.mocked(window.addEventListener).mockRestore()
  for (const [type, listener] of added.splice(0)) window.removeEventListener(type, listener)
  Reflect.deleteProperty(root, 'scrollHeight')
  Object.defineProperty(window, 'innerHeight', { configurable: true, writable: true, value: originalInner })
})

/** The heights told to the host, in order. */
function told(parent: { postMessage: ReturnType<typeof vi.fn> }): number[] {
  return parent.postMessage.mock.calls.map(([data]: unknown[]) => data)
    .filter((data): data is Record<string, unknown> => isRecord(data) && data['type'] === 'size')
    .map((data) => Number(data['height']))
}

function framed(): { postMessage: ReturnType<typeof vi.fn> } {
  fakeChannels()
  const parent = { postMessage: vi.fn() }
  frameBy(parent)
  loadWidget({ formId: FORM_ID })
  return parent
}

/** The frame resized to `inner` px tall, the page then measuring `height`. */
function resized(inner: number, height: number): void {
  window.innerHeight = inner
  measured.height = height
  window.dispatchEvent(new Event('resize'))
}

describe('the pin widget\'s size report', () => {
  it('tells its host the page\'s height after the ready message, to the host\'s origin', () => {
    const parent = framed()
    const types = parent.postMessage.mock.calls.map(([data]: unknown[]) => (isRecord(data) ? data['type'] : null))
    expect(types.indexOf('size')).toBeGreaterThan(types.indexOf('ready'))
    expect(told(parent)).toStrictEqual([1800])
    expect(parent.postMessage).toHaveBeenCalledWith({ source: 'voc-pin-widget', type: 'size', height: 1800 }, window.location.origin)
  })

  it('tells it again when the page\'s own height changes, and never the same height twice', () => {
    const parent = framed()
    measured.height = 2400
    window.dispatchEvent(new Event('load'))
    window.dispatchEvent(new Event('load'))
    expect(told(parent)).toStrictEqual([1800, 2400])
  })

  it('does not tell a growth that only follows the frame\'s own height, so the two never grow each other', () => {
    const parent = framed()
    // The host sized the frame to 1800: a 100vh section grew with it, the page by exactly as much as the frame.
    resized(1800, 1800 + (1800 - 612))
    resized(2988, 2988 + (2988 - 1800))
    expect(told(parent)).toStrictEqual([1800])
    // A change of the page's own after that is told.
    resized(2988, 5000)
    expect(told(parent)).toStrictEqual([1800, 5000])
  })

  it('tells at most 50 heights a page load', () => {
    const parent = framed()
    Array.from({ length: 80 }, (_unused, step) => 1800 + (step + 1) * 10).forEach((height) => {
      measured.height = height
      window.dispatchEvent(new Event('load'))
    })
    expect(told(parent)).toHaveLength(50)
  })

  it('tells nothing unframed (a prototype opened on its own)', () => {
    const postMessage = vi.spyOn(window, 'postMessage')
    loadWidget({ formId: FORM_ID })
    window.dispatchEvent(new Event('load'))
    expect(postMessage.mock.calls.filter(([data]) => isRecord(data) && data['type'] === 'size')).toStrictEqual([])
  })
})
