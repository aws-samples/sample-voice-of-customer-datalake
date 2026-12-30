import { describe, it, expect } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import type { ComponentProps } from 'react'
import PersonaAvatar from './PersonaAvatar'
import type { ProjectPersona } from '../../api/projectTypes'

const mockPersona: ProjectPersona = {
  persona_id: '1',
  name: 'Test User',
  tagline: 'A test persona',
  avatar_url: 'https://example.com/avatar.png',
  created_at: '',
}

/** Renders the persona without an avatar image and returns its first-letter fallback. */
function renderFallback(size?: ComponentProps<typeof PersonaAvatar>['size']) {
  render(<PersonaAvatar persona={{ ...mockPersona, avatar_url: undefined }} size={size} />)
  return screen.getByText('T')
}

describe('PersonaAvatar', () => {
  it('renders image when avatar_url is provided', () => {
    render(<PersonaAvatar persona={mockPersona} />)
    const img = screen.getByRole('img', { name: 'Test User' })
    expect(img).toHaveAttribute('src', 'https://example.com/avatar.png')
  })

  it('renders fallback with first letter when no avatar_url', () => {
    const persona = { ...mockPersona, avatar_url: undefined }
    render(<PersonaAvatar persona={persona} />)
    expect(screen.getByText('T')).toBeInTheDocument()
  })

  it('renders fallback on image error', () => {
    render(<PersonaAvatar persona={mockPersona} />)
    const img = screen.getByRole('img')
    fireEvent.error(img)
    expect(screen.getByText('T')).toBeInTheDocument()
  })

  it('applies small size class', () => {
    expect(renderFallback('sm')).toHaveClass('w-10', 'h-10')
  })

  it('applies medium size class by default', () => {
    expect(renderFallback()).toHaveClass('w-12', 'h-12')
  })

  it('applies large size class', () => {
    expect(renderFallback('lg')).toHaveClass('w-24', 'h-24')
  })

  it('renders gradient background for fallback', () => {
    expect(renderFallback()).toHaveClass('bg-accent', 'text-accent-fg')
  })

  it.each([
    ['sm', '40', 'lazy'],
    ['md', '48', 'lazy'],
    ['lg', '96', 'eager'],
  ] as const)('a %s image has its shown size, loads %s and decodes off the main thread', (size, px, loading) => {
    render(<PersonaAvatar persona={mockPersona} size={size} />)
    const img = screen.getByRole('img', { name: 'Test User' })
    expect([img.getAttribute('width'), img.getAttribute('height'), img.getAttribute('loading'),
      img.getAttribute('decoding')]).toStrictEqual([px, px, loading, 'async'])
  })
})
