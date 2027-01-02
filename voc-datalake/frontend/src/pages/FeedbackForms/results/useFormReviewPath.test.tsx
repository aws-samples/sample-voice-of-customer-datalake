/**
 * A form's Results open a review with the form named (8.00.00, G215): `/feedback/<id>?form=<form id>` under a saved
 * form's builder address, so the API reads its in-app micro-feedback answers by id there too; elsewhere the plain path.
 */
import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { formReviewPath } from '../builder/builderPaths'
import { useFormReviewPath } from './useFormReviewPath'

function Probe() {
  return <span data-testid="path">{useFormReviewPath()('fb 1')}</span>
}

function pathAt(entry: string): string | null {
  render(
    <MemoryRouter initialEntries={[entry]}>
      <Routes>
        <Route path="/feedback-forms/*" element={<Probe />} />
        <Route path="*" element={<Probe />} />
      </Routes>
    </MemoryRouter>,
  )
  return screen.getByTestId('path').textContent
}

describe('useFormReviewPath', () => {
  it("names the saved form whose Results are open", () => {
    expect(pathAt('/feedback-forms/fm_app/results/responses/r_1')).toBe('/feedback/fb%201?form=fm_app')
  })

  it('names no form for the unsaved new form', () => {
    expect(pathAt('/feedback-forms/new/results')).toBe('/feedback/fb%201')
  })

  it('names no form outside the forms pages', () => {
    expect(pathAt('/categories')).toBe('/feedback/fb%201')
  })
})

describe('formReviewPath', () => {
  it('encodes the id and the form', () => {
    expect(formReviewPath('a/b', 'f&1')).toBe('/feedback/a%2Fb?form=f%261')
    expect(formReviewPath('a', null)).toBe('/feedback/a')
  })
})
