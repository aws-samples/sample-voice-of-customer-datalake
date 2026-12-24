/**
 * The pin bridge forwards what the prototype frame posts only to the pin form of the document being shown: the frame's
 * own scripts can post any message, so a pin, a validation card request or an answer naming another form is answered
 * as failed and never reaches the public submit route (docs/prototype-builder.md → the pin bridge).
 */
import { act, render, waitFor } from '@testing-library/react'
import { QueryClientProvider } from '@tanstack/react-query'
import { useRef } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createTestQueryClient } from '../../test/query-client'
import { usePinBridge } from './usePinBridge'

const mocks = vi.hoisted(() => ({ submit: vi.fn<(formId: string, body: unknown) => Promise<unknown>>() }))
vi.mock('../../api/client', () => ({ api: { submitPrototypePin: mocks.submit } }))

const SHOWN = 'pf_0123456789abcdef'
const OTHER = 'pf_fedcba9876543210'

function Bridge({ formId }: Readonly<{ formId?: string }>) {
  const frameRef = useRef<HTMLIFrameElement>(null)
  usePinBridge(frameRef, { formId })
  return <iframe ref={frameRef} title="Prototype" />
}

function renderBridge(formId?: string) {
  render(<QueryClientProvider client={createTestQueryClient()}><Bridge formId={formId} /></QueryClientProvider>)
}

/** A message from the sandboxed frame (opaque origin), with the ports it hands over. */
function fromFrame(data: unknown, ports: readonly unknown[] = []) {
  const frame = document.querySelector('iframe')
  if (!frame?.contentWindow) throw new Error('no prototype frame')
  const event = new MessageEvent('message', { data, origin: 'null', source: frame.contentWindow })
  // jsdom's MessageEvent only takes its own MessagePort; the bridge reads `ports[0]`.
  Object.defineProperty(event, 'ports', { value: ports })
  act(() => { window.dispatchEvent(event) })
}

/** The widget loaded (naming `formId`, as the frame's script chooses) and handed over its port. */
function readyWidget(formId: string) {
  const port = { postMessage: vi.fn<(message: unknown) => void>(), close: vi.fn<() => void>() }
  fromFrame({ source: 'voc-pin-widget', type: 'ready', formId, review: false }, [port])
  return port
}

const pin = (formId: string) => ({
  source: 'voc-pin-widget', type: 'submit', formId, requestId: 'r1', body: { text: 'Broken button', pin: { selector: '#pay' } },
})
const card = (formId: string, type: 'card' | 'answer') => ({
  source: 'voc-pin-widget', type, formId, requestId: 'c1', body: { answers: {} },
})

beforeEach(() => {
  mocks.submit.mockReset().mockResolvedValue({ success: true, card: null })
})

describe('usePinBridge', () => {
  it('forwards a pin naming the shown document\'s form to that form, and answers it on the widget\'s port', async () => {
    renderBridge(SHOWN)
    const port = readyWidget(SHOWN)

    fromFrame(pin(SHOWN))

    await waitFor(() => {
      expect(port.postMessage).toHaveBeenCalledWith({ source: 'voc-pin-host', type: 'result', requestId: 'r1', ok: true })
    })
    expect(mocks.submit).toHaveBeenCalledWith(SHOWN, pin(SHOWN).body)
  })

  it('refuses a pin naming another form: answered as failed, no request sent', () => {
    renderBridge(SHOWN)
    const port = readyWidget(OTHER)

    fromFrame(pin(OTHER))

    expect(port.postMessage).toHaveBeenCalledWith({ source: 'voc-pin-host', type: 'result', requestId: 'r1', ok: false })
    expect(mocks.submit).not.toHaveBeenCalled()
  })

  it.each(['card', 'answer'] as const)('refuses a validation %s naming another form, without a request', (type) => {
    renderBridge(SHOWN)
    const port = readyWidget(SHOWN)

    fromFrame(card(OTHER, type))

    expect(port.postMessage).toHaveBeenCalledWith(expect.objectContaining({ type, requestId: 'c1', ok: false }))
    expect(mocks.submit).not.toHaveBeenCalled()
  })

  it('forwards nothing while the shown document\'s form is not known (an older read)', () => {
    renderBridge()
    const port = readyWidget(SHOWN)

    fromFrame(pin(SHOWN))

    expect(port.postMessage).toHaveBeenCalledWith(expect.objectContaining({ type: 'result', ok: false }))
    expect(mocks.submit).not.toHaveBeenCalled()
  })
})
