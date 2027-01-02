/**
 * The prototype's actions bar (7.627.00, the owner's item 3b): a menu bar (Prototype, Review) and a toolbar built
 * from DocumentCanvas's actions components, every action in both. Its links stay anchors (in the menu a `menuitem`
 * that is an `<a>`, in the toolbar an `<a>`), a panel's switch is a checkbox in the menu and pressed in the toolbar,
 * choosing an entry runs it, the toolbar is one Tab stop, and a list with no action has no menu.
 */
import { fireEvent, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Download, ExternalLink, MapPin, MessagesSquare } from 'lucide-react'
import { describe, expect, it, vi } from 'vitest'
import PrototypeActionsBar, { type PrototypeAction } from './PrototypeActionsBar'

const PROTOTYPE_URL = 'https://app.example/prototypes/p.html?Expires=1'

function actions(onFeedback = vi.fn(), onPins = vi.fn(), pinsOpen = false) {
  const prototype: PrototypeAction[] = [
    { kind: 'link', id: 'open', label: 'Open in new tab', hint: 'Opens it alone', icon: ExternalLink, href: PROTOTYPE_URL, describedBy: 'note-1' },
    { kind: 'link', id: 'download', label: 'Download .html', hint: 'Saves it', icon: Download, href: PROTOTYPE_URL, download: 'Checkout.html' },
  ]
  const review: PrototypeAction[] = [
    { kind: 'button', id: 'feedback', label: 'Feedback', hint: 'What testers said', icon: MessagesSquare, opensDialog: true, run: onFeedback },
    { kind: 'button', id: 'pins', label: 'Tester pins', hint: 'Pins beside it', icon: MapPin, pressed: pinsOpen, run: onPins },
  ]
  return { prototype, review }
}

describe('PrototypeActionsBar', () => {
  it('lists every action in its menu: the links as anchors, a panel\'s switch as a checkbox', async () => {
    const user = userEvent.setup()
    render(<PrototypeActionsBar {...actions()} />)
    await user.click(screen.getByRole('button', { name: 'Prototype' }))
    const prototypeMenu = screen.getByRole('menu', { name: 'Prototype' })
    const [open, download] = within(prototypeMenu).getAllByRole('menuitem')
    expect([open?.tagName, open?.getAttribute('href'), open?.getAttribute('target'), open?.getAttribute('rel'),
      open?.getAttribute('aria-describedby')?.split(' ').includes('note-1')])
      .toStrictEqual(['A', PROTOTYPE_URL, '_blank', 'noopener noreferrer', true])
    expect([download?.tagName, download?.getAttribute('download'), download?.getAttribute('target')]).toStrictEqual(['A', 'Checkout.html', null])
    await user.keyboard('{Escape}')
    await user.click(screen.getByRole('button', { name: 'Review' }))
    const reviewMenu = screen.getByRole('menu', { name: 'Review' })
    expect(within(reviewMenu).getByRole('menuitem', { name: 'Feedback' })).toHaveAccessibleDescription('What testers said')
    expect(within(reviewMenu).getByRole('menuitemcheckbox', { name: 'Tester pins' })).toHaveAttribute('aria-checked', 'false')
  })

  it('runs what is chosen in a menu, and closes it', async () => {
    const user = userEvent.setup()
    const onFeedback = vi.fn()
    const onPins = vi.fn()
    render(<PrototypeActionsBar {...actions(onFeedback, onPins)} />)
    await user.click(screen.getByRole('button', { name: 'Review' }))
    await user.click(screen.getByRole('menuitem', { name: 'Feedback' }))
    expect(screen.queryByRole('menu')).not.toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Review' }))
    await user.click(screen.getByRole('menuitemcheckbox', { name: 'Tester pins' }))
    expect([onFeedback.mock.calls.length, onPins.mock.calls.length]).toStrictEqual([1, 1])
  })

  it('gives the toolbar every action, links as anchors, a panel pressed while open, one Tab stop', () => {
    const onFeedback = vi.fn()
    render(<PrototypeActionsBar {...actions(onFeedback, vi.fn(), true)} />)
    const toolbar = screen.getByRole('toolbar', { name: 'Prototype tools' })
    const label = (item: HTMLElement) => item.getAttribute('aria-label')
    expect([within(toolbar).getAllByRole('button').map(label), within(toolbar).getAllByRole('link').map(label)])
      .toStrictEqual([['Feedback', 'Tester pins'], ['Open in new tab', 'Download .html']])
    expect([within(toolbar).getByRole('button', { name: 'Tester pins' }).getAttribute('aria-pressed'),
      within(toolbar).getByRole('link', { name: 'Download .html' }).getAttribute('download')]).toStrictEqual(['true', 'Checkout.html'])
    const stops = [...toolbar.querySelectorAll('[data-toolbar-item]')].filter((item) => item.getAttribute('tabindex') === '0')
    fireEvent.click(within(toolbar).getByRole('button', { name: 'Feedback' }))
    expect([stops.length, onFeedback.mock.calls.length]).toStrictEqual([1, 1])
  })

  it('has no Review menu when there is no review action (a viewer)', () => {
    render(<PrototypeActionsBar prototype={actions().prototype} review={[]} />)
    expect([screen.queryByRole('button', { name: 'Review' }), screen.getByRole('button', { name: 'Prototype' })])
      .toStrictEqual([null, expect.anything()])
  })
})
