/**
 * A JSON prototype spec rendered natively: its banner, one tab per screen, the active screen's heading and blocks
 * (text, callouts by tone, stats, lists, buttons, forms), and the buttons and forms that move between screens.
 */
import { describe, expect, it } from 'vitest'
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import PrototypeRenderer from './PrototypeRenderer'
import type { PrototypeSpec } from './prototypeSpec'

const SPEC: PrototypeSpec = {
  banner: 'Demo prototype',
  screens: [
    {
      id: 'home', label: 'Home', heading: 'Your trips', subheading: 'Two upcoming',
      blocks: [
        { type: 'text', text: 'Welcome back' },
        { type: 'callout', text: 'Check-in opens soon' },
        { type: 'callout', tone: 'success', text: 'Seat confirmed' },
        { type: 'callout', tone: 'sparkle', text: 'An unknown tone' },
        { type: 'stats', items: [{ label: 'Trips', value: '2' }] },
        { type: 'list', title: 'Upcoming', items: [{ title: 'Lisbon', subtitle: 'May 3', badge: 'Booked' }, { title: 'Oslo' }] },
        {
          type: 'buttons',
          items: [{ label: 'Book a trip', goto: 'book' }, { label: 'Nowhere', goto: 'missing', tone: 'secondary' }, { label: 'No target' }],
        },
        { type: 'chart' },
      ],
    },
    {
      id: 'book', heading: 'Choose a city',
      blocks: [{
        type: 'form', title: 'Where to?',
        fields: [
          { label: 'City', placeholder: 'Lisbon or Oslo' },
          { label: 'Email', type: 'email', placeholder: 'you@example.com' },
          { label: 'Notes', type: 'textarea', placeholder: 'Anything else' },
        ],
        submit: { label: 'Search', goto: 'done' },
      }],
    },
    { id: 'done', label: 'Done', blocks: [{ type: 'form', submit: { label: 'Send' } }] },
    { id: 'empty', label: 'Empty' },
  ],
}

const screenHeading = () => screen.queryByRole('heading', { level: 3 })

/** Render the spec and press the button named `name` (a screen tab or a block's button). */
async function press(name: string) {
  const user = userEvent.setup()
  render(<PrototypeRenderer spec={SPEC} />)
  await user.click(screen.getByRole('button', { name }))
  return user
}

describe('PrototypeRenderer — the first screen', () => {
  it('says so when the spec has no screens', () => {
    render(<PrototypeRenderer spec={{ screens: [] }} />)
    expect(screen.getByText('No screens in prototype.')).toBeInTheDocument()
  })

  it('shows the banner and the first screen’s heading, subheading and text', () => {
    render(<PrototypeRenderer spec={SPEC} />)
    expect(screen.getByText('Demo prototype')).toBeInTheDocument()
    expect(screenHeading()).toHaveTextContent('Your trips')
    expect(screen.getByText('Two upcoming')).toBeInTheDocument()
    expect(screen.getByText('Welcome back')).toBeInTheDocument()
  })

  it('names each screen’s tab by its label, or by its id when it has none', () => {
    render(<PrototypeRenderer spec={SPEC} />)
    const tabs = within(screen.getByRole('navigation')).getAllByRole('button').map((tab) => tab.textContent)
    expect(tabs).toStrictEqual(['Home', 'book', 'Done', 'Empty'])
  })

  it.each([
    ['an info callout by default', 'Check-in opens soon', 'text-info'],
    ['a success callout', 'Seat confirmed', 'text-ok'],
    ['an unknown tone in the neutral style', 'An unknown tone', 'text-text'],
  ])('draws %s', (_case, text, toneClass) => {
    render(<PrototypeRenderer spec={SPEC} />)
    expect(screen.getByText(text)).toHaveClass(toneClass)
  })

  it('shows each stat with its value', () => {
    render(<PrototypeRenderer spec={SPEC} />)
    expect(screen.getByText('Trips').parentElement).toHaveTextContent('Trips2')
  })

  it('lists the items under the list title, each with its subtitle and badge when it has them', () => {
    render(<PrototypeRenderer spec={SPEC} />)
    const items = within(screen.getByRole('list')).getAllByRole('listitem').map((item) => item.textContent)
    expect(screen.getByRole('heading', { level: 4, name: 'Upcoming' })).toBeInTheDocument()
    expect(items).toStrictEqual(['LisbonMay 3Booked', 'Oslo'])
  })

  it('names a block type it cannot draw', () => {
    render(<PrototypeRenderer spec={SPEC} />)
    expect(screen.getByText('(Unsupported block type: chart)')).toBeInTheDocument()
  })

  it('lays the spec on a readable, centred column by default', () => {
    const { container } = render(<PrototypeRenderer spec={SPEC} />)
    expect(container.firstElementChild).toHaveClass('max-w-2xl', 'mx-auto')
  })

  it('replaces the default column with the measure the caller passes', () => {
    const { container } = render(<PrototypeRenderer spec={SPEC} measureClassName="max-w-6xl" />)
    expect(container.firstElementChild).not.toHaveClass('max-w-2xl')
  })
})

describe('PrototypeRenderer — moving between screens', () => {
  it('opens the screen a button points at', async () => {
    await press('Book a trip')
    expect(screenHeading()).toHaveTextContent('Choose a city')
  })

  it.each(['Nowhere', 'No target'])('stays on the screen when "%s" points at no screen of the spec', async (name) => {
    await press(name)
    expect(screenHeading()).toHaveTextContent('Your trips')
  })

  it('opens a screen from its tab, without a heading when the screen has none', async () => {
    await press('Done')
    expect(screenHeading()).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Send' })).toBeInTheDocument()
  })

  it('shows nothing but the tabs on a screen with no blocks', async () => {
    await press('Empty')
    expect(screen.queryByText('Welcome back')).not.toBeInTheDocument()
    expect(screen.getByRole('navigation')).toBeInTheDocument()
  })
})

describe('PrototypeRenderer — forms', () => {
  it('draws the form’s title and a field of each type', async () => {
    await press('book')
    expect(screen.getByRole('heading', { level: 4, name: 'Where to?' })).toBeInTheDocument()
    expect(screen.getByPlaceholderText('Lisbon or Oslo')).toHaveAttribute('type', 'text')
    expect(screen.getByPlaceholderText('you@example.com')).toHaveAttribute('type', 'email')
    expect(screen.getByPlaceholderText('Anything else').tagName).toBe('TEXTAREA')
  })

  it('opens the screen a submitted form points at', async () => {
    const user = await press('book')
    await user.click(screen.getByRole('button', { name: 'Search' }))
    expect(screen.getByRole('button', { name: 'Send' })).toBeInTheDocument()
    expect(screen.queryByText('✓ Submitted (mock)')).not.toBeInTheDocument()
  })

  it('confirms a submitted form that points at no screen', async () => {
    const user = await press('Done')
    await user.click(screen.getByRole('button', { name: 'Send' }))
    expect(screen.getByText('✓ Submitted (mock)')).toBeInTheDocument()
  })
})
