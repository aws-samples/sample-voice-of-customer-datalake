/**
 * The composer's attachments and controls: a picked file shows as a removable chip and is sent as a content part
 * beside the text; a file of an unknown type, a sixth file, one past the size budget or one the browser cannot read is
 * refused with a reason;
 * Send waits for something to send and for nothing to block it, Stop replaces it while the answer streams, the
 * counter flags an over-long message, a suggested prompt fills the box, and the web search toggle switches the
 * assistant's setting.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import type { ComponentProps } from 'react'
import { renderWithQueryClient } from '../../test/query-client'
import { pageFileInput, textFile } from '@test/textFiles'
import { readerThat } from '@test/fileReaderDouble'
import Composer from './Composer'
import { useComposerDrafts } from '../store/composerDrafts'
import { useAssistantUiStore } from '../store/assistantStore'

type Props = ComponentProps<typeof Composer>

function renderComposer(overrides: Partial<Props> = {}) {
  const props: Props = {
    threadId: 't1', streaming: false, blockedReason: null, webSearchAvailable: false, onSend: vi.fn(), onStop: vi.fn(),
    ...overrides,
  }
  const view = renderWithQueryClient(<Composer {...props} />)
  return {
    props,
    rerender: (next: Partial<Props>) => view.rerender(<Composer {...props} {...next} />),
    user: userEvent.setup({ applyAccept: false }),
    box: screen.getByRole('textbox', { name: 'Message the assistant' }),
  }
}

const sendButton = () => screen.getByRole('button', { name: 'Send' })

beforeEach(() => {
  useComposerDrafts.getState().reset()
  useAssistantUiStore.setState({ useWebSearch: true })
})

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('Composer attachments', () => {
  it('sends a picked image beside the text, then clears the chip', async () => {
    const { props, user, box } = renderComposer()
    await user.upload(pageFileInput(), new File(['PNG'], 'shot.png', { type: 'image/png' }))
    await screen.findByRole('button', { name: 'Remove shot.png' })
    await user.type(box, 'read this{Enter}')

    expect(props.onSend).toHaveBeenCalledWith([
      { type: 'text', text: 'read this' },
      { type: 'image', source: { type: 'data', value: 'UE5H', mimeType: 'image/png' }, metadata: { name: 'shot.png', mimeType: 'image/png' } },
    ], undefined)
    expect(screen.queryByRole('button', { name: 'Remove shot.png' })).not.toBeInTheDocument()
  })

  it('sends a document alone, and a removed chip leaves nothing to send', async () => {
    const { user } = renderComposer()
    await user.upload(pageFileInput(), textFile('a,b', 'reviews.csv'))
    const chip = await screen.findByRole('button', { name: 'Remove reviews.csv' })
    expect(sendButton()).toBeEnabled()

    await user.click(chip)

    expect(sendButton()).toBeDisabled()
  })

  it('refuses a file of a type the assistant cannot read', async () => {
    const { user } = renderComposer()

    await user.upload(pageFileInput(), new File(['zip'], 'archive.zip', { type: 'application/zip' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Only images (PNG, JPEG, GIF, WebP) and documents')
  })

  it('keeps five files and refuses the sixth', async () => {
    const { user } = renderComposer()
    const files = Array.from({ length: 6 }, (_, i) => textFile(`note ${String(i)}`, `n${String(i)}.txt`, 'text/plain'))

    await user.upload(pageFileInput(), files)

    expect(await screen.findByRole('alert')).toHaveTextContent('You can attach at most 5 files.')
    expect(screen.getAllByRole('button', { name: /^Remove n\d\.txt$/ })).toHaveLength(5)
  })

  it('refuses a file past the total size budget', async () => {
    const { user } = renderComposer()

    await user.upload(pageFileInput(), textFile('a'.repeat(2_200_000), 'big.txt', 'text/plain'))

    expect(await screen.findByRole('alert')).toHaveTextContent('Attachments can total at most 2.1 MB.')
  })

  it('says a file the browser cannot read could not be read, and attaches nothing', async () => {
    vi.stubGlobal('FileReader', readerThat('error'))
    const { user } = renderComposer()

    await user.upload(pageFileInput(), textFile('a,b', 'reviews.csv'))

    expect(await screen.findByRole('alert')).toHaveTextContent('The file could not be read.')
    expect(screen.queryByRole('button', { name: 'Remove reviews.csv' })).not.toBeInTheDocument()
    expect(sendButton()).toBeDisabled()
  })
})

describe('Composer controls', () => {
  it('waits for text before Send is enabled', async () => {
    const { user, box } = renderComposer()
    expect(sendButton()).toBeDisabled()

    await user.type(box, 'hello')

    expect(sendButton()).toBeEnabled()
  })

  it('says why sending is blocked and keeps Send off', async () => {
    const { user, box } = renderComposer({ blockedReason: 'Approve or decline the pending action to continue.' })
    await user.type(box, 'hello{Enter}')

    expect(screen.getByText('Approve or decline the pending action to continue.')).toBeInTheDocument()
    expect(sendButton()).toBeDisabled()
  })

  it('offers Stop instead of Send while the answer streams', async () => {
    const { props, user } = renderComposer({ streaming: true })

    await user.click(screen.getByRole('button', { name: 'Stop' }))

    expect(props.onStop).toHaveBeenCalledTimes(1)
    expect(screen.queryByRole('button', { name: 'Send' })).not.toBeInTheDocument()
  })

  it('counts the characters and refuses a message over the limit', async () => {
    const { user, box } = renderComposer()
    await user.click(box)

    await user.paste('a'.repeat(8001))

    expect(screen.getByText('8,001 / 8,000')).toBeInTheDocument()
    expect(sendButton()).toBeDisabled()
  })

  it('fills the box with a suggested prompt, cut to the limit, and with the next one when it changes', () => {
    const { rerender, box } = renderComposer({ draft: 'b'.repeat(9000) })
    expect(box).toHaveValue('b'.repeat(8000))

    rerender({ draft: 'Summarise the week' })

    expect(box).toHaveValue('Summarise the week')
  })

  it('switches web search off and on where the deployment has it', async () => {
    const { user } = renderComposer({ webSearchAvailable: true })
    const toggle = screen.getByRole('button', { name: 'Search the web' })
    expect(toggle).toHaveAttribute('aria-pressed', 'true')

    await user.click(toggle)

    expect(toggle).toHaveAttribute('aria-pressed', 'false')
    expect(useAssistantUiStore.getState().useWebSearch).toBe(false)
  })

  it('has no web search toggle where the deployment has none', () => {
    renderComposer()

    expect(screen.queryByRole('button', { name: 'Search the web' })).not.toBeInTheDocument()
  })

  it('opens the file picker from the attach button', async () => {
    const { user } = renderComposer()
    const pick = vi.spyOn(pageFileInput(), 'click')

    await user.click(screen.getByRole('button', { name: 'Attach an image or document' }))

    expect(pick).toHaveBeenCalledWith()
  })
})
