/**
 * @fileoverview A rejected knowledge-pack version's documents say Rejected (voc-lead's 7.213.00, the open point of
 * 7.212.00): never the draft's "proposed" note, nor the approved one's "Accepted".
 */
import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { ReadOnlyNote } from '../../../components/Document/surface/ReadOnlyNote'
import { knowledgeAdapter } from './knowledgeDocument'

describe('a rejected knowledge-pack version', () => {
  it('is read only as rejected, never as a proposal or as accepted', () => {
    expect(['draft', 'approved', 'rejected'].map((status) =>
      knowledgeAdapter('storefront', '=2E', 'architecture', status, 'Architecture').permissions.edit))
      .toStrictEqual(['proposalOnly', 'decided', 'rejected'])
  })

  it('says Rejected in its note', () => {
    render(<ReadOnlyNote reason="rejected" olderVersion={null} />)
    const note = screen.getByRole('note')
    expect(note).toHaveTextContent('Rejected. A rejected version never changes, and the agents never read it.')
    expect(note).not.toHaveTextContent(/Accepted|proposed/)
  })
})
