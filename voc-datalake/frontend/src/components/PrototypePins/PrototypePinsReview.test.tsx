/**
 * The host half of the prototype pin widget: the bridge forwards a validated pin to
 * the public submit route and answers the frame; editors get the pin list, threads,
 * resolve / reopen and markers. Messages from anywhere but the frame are ignored.
 */
import { act, fireEvent, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { ApiError } from '../../lib/errors'
import { createAppQueryClient } from '../../api/queryPolicies'
import { createTestQueryClient, renderWithQueryClient } from '../../test/query-client'
import { hideMessage, parseWidgetMessage, showMessage } from './pinMessages'
import PrototypePinsReview from './PrototypePinsReview'
import type { PrototypePin } from '../../api/prototypePinsApi'

// jsdom has no scrollIntoView, which the review calls to bring its frame into view as the pins panel opens (7.619.00).
Object.defineProperty(HTMLElement.prototype, 'scrollIntoView', { value: vi.fn(), configurable: true })

const mocks = vi.hoisted(() => ({
  submit: vi.fn<(formId: string, body: unknown) => Promise<unknown>>(),
  fetchApi: vi.fn<(endpoint: string, options?: RequestInit) => Promise<unknown>>(),
}))

vi.mock('../../api/client', () => ({
  api: { submitPrototypePin: mocks.submit },
  fetchApi: mocks.fetchApi,
}))

const FORM_ID = 'pf_0123456789abcdef'
const PINS_PATH = '/projects/proj_1/prototypes/prototype_1/pins'
const PIN = {
  pin_id: 'pin_20261005120000000000abcdef', status: 'open', comment: 'The Pay button does nothing',
  flagged: false, created_at: '2026-10-05T12:00:00Z', addressed_by: null,
  anchor: { selector: '#pay', text_snippet: 'Pay now', route: '#/checkout', bbox: { x: 1, y: 2, w: 3, h: 4 } },
  console: [{ level: 'error', message: 'TypeError' }], replies: [],
}

function frameWindow(): Window {
  const frame = document.querySelector('iframe')
  if (!frame?.contentWindow) throw new Error('no prototype frame')
  return frame.contentWindow
}

// The prototype frame is sandboxed without allow-same-origin: its messages carry the opaque origin.
function fromFrame(data: unknown, origin = 'null', ports: readonly unknown[] = []) {
  const event = new MessageEvent('message', { data, origin, source: frameWindow() })
  // jsdom's MessageEvent only takes its own MessagePort; the bridge reads `ports[0]`.
  Object.defineProperty(event, 'ports', { value: ports })
  act(() => {
    window.dispatchEvent(event)
  })
}

/** The widget's side of its private channel: what the host posts on the port it was handed. */
function widgetPort() {
  return { postMessage: vi.fn<(message: unknown) => void>(), close: vi.fn<() => void>() }
}

const readyMessage = { source: 'voc-pin-widget', type: 'ready', formId: FORM_ID, review: false }

/** A widget that loaded and handed over its port. */
function readyWidget(review = false) {
  const port = widgetPort()
  fromFrame({ ...readyMessage, review }, 'null', [port])
  return port
}

const submitMessage = {
  source: 'voc-pin-widget', type: 'submit', formId: FORM_ID, requestId: 'r1',
  body: { text: 'Broken button', pin: { selector: '#pay' } },
}

function renderReview(canEdit: boolean, client = createTestQueryClient()) {
  return renderWithQueryClient(
    <PrototypePinsReview projectId="proj_1" documentId="prototype_1" formId={FORM_ID} url="https://app.example/prototypes/p.html"
      title="Prototype" canEdit={canEdit} />,
    client,
  )
}

const cardMessage = (requestId: string) => ({ source: 'voc-pin-widget', type: 'card', formId: FORM_ID, requestId, body: { answers: {} } })

/** Two frame loads, each asking for the card on its own port; what each port was answered. The app's own query client:
 * the card is kept for its `prototype-card` family's five minutes, and its retries are the card's own. */
async function askTwice(client = createAppQueryClient()) {
  renderReview(false, client)
  const answers = []
  for (const requestId of ['v1', 'v2']) {
    const port = readyWidget()
    fromFrame(cardMessage(requestId))
    await waitFor(() => { expect(port.postMessage).toHaveBeenCalledWith(expect.objectContaining({ type: 'card', requestId })) })
    answers.push(port.postMessage.mock.calls.at(-1)?.[0])
  }
  return answers
}

beforeEach(() => {
  mocks.submit.mockReset().mockResolvedValue({ success: true })
  mocks.fetchApi.mockReset().mockImplementation((endpoint) => {
    if (endpoint === PINS_PATH) return Promise.resolve({ pins: [PIN, { status: 'open' }] })
    if (endpoint.endsWith('/resolve')) return Promise.resolve({ pin: { ...PIN, status: 'resolved' } })
    if (endpoint.endsWith('/replies')) return Promise.resolve({ pin: PIN })
    return Promise.reject(new Error(`unrouted ${endpoint}`))
  })
})

describe('the bridge', () => {
  it('forwards a widget pin to the public submit route and answers on the widget port, never the window', async () => {
    renderReview(false)
    const windowPost = vi.spyOn(frameWindow(), 'postMessage')
    const port = readyWidget()

    fromFrame(submitMessage)

    await waitFor(() => expect(port.postMessage).toHaveBeenCalledWith(
      { source: 'voc-pin-host', type: 'result', requestId: 'r1', ok: true }))
    expect(mocks.submit).toHaveBeenCalledWith(FORM_ID, submitMessage.body)
    expect(windowPost).not.toHaveBeenCalled()
  })

  it('reports a failed submit back to the widget', async () => {
    mocks.submit.mockRejectedValue(new Error('API Error: 429'))
    renderReview(false)
    const port = readyWidget()

    fromFrame(submitMessage)

    await waitFor(() => expect(port.postMessage).toHaveBeenCalledWith(
      expect.objectContaining({ type: 'result', ok: false })))
  })

  it('asks for the validation card once per form for the page session, and hands every frame load the same card', async () => {
    mocks.submit.mockResolvedValue({ success: true, card: { revision: 2, questions: [{ id: 'q' }] } })
    const answers = await askTwice()
    expect(answers).toStrictEqual(['v1', 'v2'].map((requestId) => (
      { source: 'voc-pin-host', type: 'card', requestId, ok: true, card: { revision: 2, questions: [{ id: 'q' }] } })))
    expect(mocks.submit).toHaveBeenCalledExactlyOnceWith(FORM_ID, { answers: {} })
  })

  it("keeps a form's 400 validation_closed as no card", async () => {
    mocks.submit.mockRejectedValue(new ApiError(400, 'This prototype asks no validation questions', 'validation_closed'))
    expect(await askTwice()).toStrictEqual(['v1', 'v2'].map((requestId) => ({ source: 'voc-pin-host', type: 'card', requestId, ok: true })))
    expect(mocks.submit).toHaveBeenCalledExactlyOnceWith(FORM_ID, { answers: {} })
  })

  it('asks for the card again after any other failure (a throttle, another 400)', async () => {
    mocks.submit.mockRejectedValueOnce(new ApiError(429, 'Too many requests'))
      .mockRejectedValueOnce(new ApiError(400, 'Invalid response', 'answer_invalid'))
    expect(await askTwice()).toStrictEqual(['v1', 'v2'].map((requestId) => ({ source: 'voc-pin-host', type: 'card', requestId, ok: false })))
    // Q5 (7.71.02): one request per frame load, never the app's retry of a 429 on the shared public throttle.
    expect(mocks.submit).toHaveBeenCalledTimes(2)
  })

  it('swaps to the new port when the frame reloads, closing the old one', async () => {
    renderReview(false)
    const first = readyWidget()
    const second = readyWidget()

    fromFrame(submitMessage)

    await waitFor(() => expect(second.postMessage).toHaveBeenCalledWith(expect.objectContaining({ type: 'result' })))
    expect([first.close.mock.calls.length, first.postMessage.mock.calls.length]).toStrictEqual([1, 0])
  })

  it('still stores a pin from a widget that sent no port (it just gets no answer)', async () => {
    renderReview(false)
    fromFrame(readyMessage)
    fromFrame(submitMessage)

    await waitFor(() => expect(mocks.submit).toHaveBeenCalledTimes(1))
  })

  it('accepts its opaque-origin (sandboxed) frame and a pre-sandbox same-origin one', async () => {
    renderReview(false)
    fromFrame(submitMessage, 'null')
    fromFrame({ ...submitMessage, requestId: 'r2' }, window.location.origin)

    await waitFor(() => expect(mocks.submit).toHaveBeenCalledTimes(2))
  })

  it('renders the URL prototype in an opaque-origin sandbox: scripts and popups, never same-origin', () => {
    renderReview(false)
    const frame = document.querySelector('iframe')
    expect(frame?.getAttribute('src')).toBe('https://app.example/prototypes/p.html')
    expect(frame?.getAttribute('sandbox')).toBe('allow-scripts allow-popups')
  })

  it('ignores another origin, another window and malformed messages', () => {
    renderReview(false)
    // Our frame's window, navigated to another site: same contentWindow, refused.
    fromFrame(submitMessage, 'https://evil.example')
    window.dispatchEvent(new MessageEvent('message', { data: submitMessage, origin: 'null', source: window }))
    window.dispatchEvent(new MessageEvent('message', { data: submitMessage, origin: window.location.origin, source: window }))
    fromFrame({ ...submitMessage, formId: "x'); alert(1)" })
    fromFrame({ ...submitMessage, body: { text: '', pin: {} } })

    expect(mocks.submit).not.toHaveBeenCalled()
  })

  it('does not list pins for someone who cannot edit the project', () => {
    renderReview(false)
    expect(screen.queryByRole('button', { name: /Tester pins/ })).toBeNull()
    expect(mocks.fetchApi).not.toHaveBeenCalled()
  })
})

describe('the review overlay', () => {
  async function openPanel() {
    fireEvent.click(screen.getByRole('button', { name: 'Tester pins' }))
    await screen.findByText('Tester pins (1)')
  }

  it('fetches nothing until the panel is opened', () => {
    renderReview(true)
    expect(mocks.fetchApi).not.toHaveBeenCalled()
  })

  it('lists pins (dropping id-less ones) with their anchor, and resolves one', async () => {
    renderReview(true)
    await openPanel()

    expect(screen.getByText('The Pay button does nothing')).toBeInTheDocument()
    expect(screen.getByText('#pay')).toBeInTheDocument()
    expect(screen.getByText('Console errors: 1')).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: /Resolve/ }))
    await waitFor(() => expect(mocks.fetchApi).toHaveBeenCalledWith(`${PINS_PATH}/${PIN.pin_id}/resolve`,
      { method: 'POST' }))
  })

  it('sends a reply', async () => {
    renderReview(true)
    await openPanel()

    fireEvent.change(screen.getByPlaceholderText('Reply to the tester…'), { target: { value: 'On it' } })
    fireEvent.click(screen.getByRole('button', { name: 'Reply' }))

    await waitFor(() => expect(mocks.fetchApi).toHaveBeenCalledWith(`${PINS_PATH}/${PIN.pin_id}/replies`,
      { method: 'POST', body: JSON.stringify({ text: 'On it' }) }))
  })

  it('posts markers to the frame when asked, and only markers', async () => {
    renderReview(true)
    await openPanel()
    const port = readyWidget()

    fireEvent.click(screen.getByRole('checkbox', { name: 'Show pins on the prototype' }))

    await waitFor(() => expect(port.postMessage).toHaveBeenCalledWith(expect.objectContaining({ type: 'show' })))
    expect(JSON.stringify(port.postMessage.mock.calls)).not.toContain('The Pay button does nothing')
  })

  it('opens itself with markers when the prototype was opened with ?review=1', async () => {
    renderReview(true)
    readyWidget(true)

    await screen.findByText('Tester pins (1)')
    expect(screen.getByRole('checkbox', { name: 'Show pins on the prototype' })).toBeChecked()
  })
})

describe('pin messages', () => {
  it('accepts a ready message and defaults its review flag', () => {
    expect(parseWidgetMessage({ source: 'voc-pin-widget', type: 'ready', formId: FORM_ID }))
      .toStrictEqual({ source: 'voc-pin-widget', type: 'ready', formId: FORM_ID, review: false })
  })

  it.each([null, 'x', { source: 'other', type: 'submit' }, { ...submitMessage, requestId: 'r'.repeat(41) },
    { ...submitMessage, body: { text: 'x'.repeat(2001), pin: {} } }])('rejects %j', (data) => {
    expect(parseWidgetMessage(data)).toBeNull()
  })

  it('numbers markers in list order and carries no comment', () => {
    const pin: PrototypePin = { ...PIN, status: 'open', addressed_by: '' }
    expect(showMessage([pin, { ...pin, pin_id: 'p2' }])).toStrictEqual({
      source: 'voc-pin-host', type: 'show', pins: [
        { pin_id: PIN.pin_id, number: 1, selector: '#pay', bbox: PIN.anchor.bbox, status: 'open' },
        { pin_id: 'p2', number: 2, selector: '#pay', bbox: PIN.anchor.bbox, status: 'open' },
      ],
    })
    expect(hideMessage()).toStrictEqual({ source: 'voc-pin-host', type: 'hide' })
  })
})

describe('the prototype at its designed length (7.627.00, the owner\'s item 3a)', () => {
  const box = () => screen.getByTestId('prototype-frame-box')
  const sizeMessage = (height: number) => ({ source: 'voc-pin-widget', type: 'size', height })

  it('keeps the row\'s own height while the page has told none (an older version)', () => {
    renderReview(false)
    readyWidget()
    expect([box().style.height, box().parentElement?.className.includes('lg:h-[min(')]).toStrictEqual(['', true])
  })

  it('shows the frame at the height the page told, the row following it (the page scrolls, never the frame)', () => {
    renderReview(false)
    readyWidget()
    fromFrame(sizeMessage(2400))
    expect(box().style.height).toBe('2400px')
    expect(box().parentElement?.className).not.toContain('lg:h-[min(')
    expect(box().parentElement?.parentElement?.className).not.toContain('overflow-hidden')
  })

  it('takes a later height, caps one past 20,000 px and ignores what another window says', () => {
    renderReview(false)
    readyWidget()
    fromFrame(sizeMessage(1800))
    fromFrame(sizeMessage(99_999))
    expect(box().style.height).toBe('20000px')
    act(() => {
      window.dispatchEvent(new MessageEvent('message', { data: sizeMessage(300), origin: 'null', source: window }))
    })
    expect(box().style.height).toBe('20000px')
  })
})
