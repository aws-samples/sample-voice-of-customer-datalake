/**
 * @fileoverview Readiness names the Kiro harness's check "Kiro CLI" (7.615.00; the models note, section 4), as every
 * other place names the harness, never "Kiro harness".
 */
import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import { parseReadiness } from '../../api/engineeringReadinessApi'
import { ReadinessList } from './ReadinessChecks'

describe('the Kiro check, by its name', () => {
  it('is "Kiro CLI"', () => {
    const checks = parseReadiness({ checks: [{ id: 'kiro', status: 'pass', detail: 'ok' }] })
    render(<ReadinessList checks={checks} label="Checks" />)
    expect([screen.queryByText('Kiro CLI')?.textContent, screen.queryByText('Kiro harness')]).toStrictEqual(['Kiro CLI', null])
  })
})
