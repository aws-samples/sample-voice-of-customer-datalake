/**
 * @fileoverview The dashboard's PDF export: it prints a document titled "Dashboard Report" whose content is the
 * dashboard report of the figures it was given. The print step itself (the hidden frame) is printUtils' own spec.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen } from '@testing-library/react'
import type { ReactElement } from 'react'
import { generateDashboardPDF } from './dashboardPdfGenerator'
import type { DashboardPDFProps } from './DashboardPDFContent'

const printed = vi.hoisted(() => ({ documents: new Array<{ title: string; content: ReactElement }>() }))

vi.mock('../../utils/printUtils', () => ({
  createPdfGenerator: (title: string, build: (props: DashboardPDFProps) => ReactElement) =>
    (props: DashboardPDFProps) => { printed.documents.push({ title, content: build(props) }) },
}))

const FIGURES: DashboardPDFProps = {
  timeRange: 'Last 7 days',
  totalFeedback: 4321,
  avgSentiment: 0.2,
  urgentCount: 3,
  sourcesCount: 2,
  dailyTotals: [],
  sentimentBreakdown: [],
  categoryBreakdown: [],
  sourceBreakdown: [],
  urgentItems: [],
}

beforeEach(() => {
  printed.documents.length = 0
})

describe('generateDashboardPDF', () => {
  it('prints one document titled "Dashboard Report"', () => {
    generateDashboardPDF(FIGURES)
    expect(printed.documents.map((doc) => doc.title)).toStrictEqual(['Dashboard Report'])
  })

  it('prints the dashboard report of the figures it was given', () => {
    generateDashboardPDF(FIGURES)
    render(<>{printed.documents.at(0)?.content}</>)
    expect(screen.getByRole('heading', { name: 'Dashboard Report' })).toBeInTheDocument()
    expect(screen.getByText('4,321')).toBeInTheDocument()
  })
})
