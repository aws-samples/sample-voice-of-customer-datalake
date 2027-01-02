/**
 * @fileoverview A persona answer's avatar in the thread (7.615.00): a saved conversation keeps the signed link its
 * answer came with, and a workspace's lasts 15 minutes, so a conversation reopened later meets an expired one. Its
 * card then shows the persona's icon, never a broken image, as pages/ProjectDetail/PersonaAvatar.tsx does.
 */
import { describe, expect, it } from 'vitest'
import { fireEvent, screen } from '@testing-library/react'
import { renderWithQueryClient } from '@test/query-client'
import { TestRouter } from '@test/TestRouter'
import { PersonaAnswers } from './messageParts'
import type { PersonaResponse } from './messageHelpers'

const SIGNED = 'https://cdn.example.com/ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/avatars/pa.jpeg?Expires=1&Signature=s'
const ANSWER: PersonaResponse = {
  persona_id: 'pa', name: 'Ada', avatar_url: SIGNED, answer: 'Late again.', citations: undefined,
}

function card(): HTMLElement {
  renderWithQueryClient(<TestRouter><PersonaAnswers responses={[ANSWER]} /></TestRouter>)
  return screen.getByRole('listitem')
}

describe('a persona answer\'s avatar', () => {
  it('shows the picture while its link works', () => {
    expect(card().querySelector('img')).toHaveAttribute('src', SIGNED)
  })

  it('reserves its 32 px box and loads lazily, off the main thread (a thread scrolls)', () => {
    const img = card().querySelector('img')
    expect([img?.getAttribute('width'), img?.getAttribute('height'), img?.getAttribute('loading'),
      img?.getAttribute('decoding')]).toStrictEqual(['32', '32', 'lazy', 'async'])
  })

  it('falls back to the icon once its link has expired, never a broken image', () => {
    const item = card()
    fireEvent.error(screen.getByRole('presentation'))
    expect([item.querySelector('img'), item.querySelector('svg') !== null]).toStrictEqual([null, true])
  })
})
