/**
 * A revision says when an inherited visual could not be read (G189): the generator skips a visual whose extraction
 * failed, so the revise dialog tells the user instead of building with less grounding in silence.
 */
import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { renderWithQueryClient } from '../../test/query-client'
import { PrototypeView } from './DocumentPrototypeView'
import { inheritedExtraSources, type InheritedExtraSources } from './documentLineage'
import { productDoc, prototypeDoc } from './prototype-fixtures'

const GROUNDED = prototypeDoc({
  document_id: 'proto_1',
  derivation: {
    sources: [], selected_document_count: 0, feedback_count: 0, persona_ids: [],
    visual_document_ids: ['pd_ok', 'pd_failed', 'pd_busy'], product_context_included: false,
  },
})

const READY = productDoc({ doc_id: 'pd_ok', filename: 'home.png' })
const DOCS = [
  READY,
  productDoc({ doc_id: 'pd_failed', filename: 'cart.png', status: 'failed' }),
  productDoc({ doc_id: 'pd_busy', filename: 'pay.png', status: 'extracting' }),
]

describe('inheritedExtraSources counts the visuals it cannot use', () => {
  it('counts a failed extraction, never one still running, and still sends every present id', () => {
    const sources = inheritedExtraSources(GROUNDED, [], DOCS)
    expect(sources.visualIds).toStrictEqual(['pd_ok', 'pd_failed', 'pd_busy'])
    expect(sources.visualsUnready).toBe(1)
  })

  it('counts none when every inherited visual is ready', () => {
    expect(inheritedExtraSources(GROUNDED, [], [READY, productDoc({ doc_id: 'pd_failed', filename: 'cart.png' })])
      .visualsUnready).toBe(0)
  })

  it('counts none while the product docs are unknown (nothing was learned)', () => {
    expect(inheritedExtraSources(GROUNDED, []).visualsUnready).toBe(0)
  })
})

const SOURCES: InheritedExtraSources = {
  useProductContext: false, useResearch: false, researchIds: [], visualIds: ['pd_failed'], visualsUnready: 1,
  designSystem: null,
}

function renderView(extraSources: InheritedExtraSources) {
  return renderWithQueryClient(
    <PrototypeView projectId="proj_1" documentId="doc_v1" html="<!doctype html><html><body>Hi</body></html>"
      title="Checkout" prototypeFormat="html" sourcePrdId="" sourcePrfaqId="" sourcesDropped={false}
      extraSources={extraSources} canEdit />,
  )
}

describe('the revise dialog', () => {
  it('says an inherited visual could not be read', async () => {
    renderView(SOURCES)
    await userEvent.setup().click(screen.getByRole('button', { name: /revise with feedback/i }))
    expect(screen.getByTestId('revision-visuals-note')).toHaveTextContent(/could not be read/i)
  })

  it('says nothing when every inherited visual can be used', async () => {
    renderView({ ...SOURCES, visualsUnready: 0 })
    await userEvent.setup().click(screen.getByRole('button', { name: /revise with feedback/i }))
    expect(screen.queryByTestId('revision-visuals-note')).not.toBeInTheDocument()
  })
})
