/**
 * @fileoverview The Categories page's PDF export: one document titled "Categories Analysis Report" whose content is
 * the categories report of the analysis it was given (the print frame itself is printUtils' own spec).
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen } from '@testing-library/react'
import type { ReactElement } from 'react'
import { generateCategoriesPDF } from './categoriesPdfGenerator'
import type { CategoriesPDFProps } from './CategoriesPDFContent'

const printed = vi.hoisted(() => ({ titles: new Array<string>(), reports: new Array<ReactElement>() }))

vi.mock('../../utils/printUtils', () => ({
  createPdfGenerator: (title: string, report: (analysis: CategoriesPDFProps) => ReactElement) =>
    (analysis: CategoriesPDFProps) => {
      printed.titles.push(title)
      printed.reports.push(report(analysis))
    },
}))

const ANALYSIS: CategoriesPDFProps = {
  categoryData: [{ name: 'delivery', value: 12, color: '#8e48ff' }],
  sentimentData: [],
  wordCloudData: [],
  totalIssues: 12,
  avgSentiment: 0,
  timeRange: 'Last 30 days',
}

beforeEach(() => {
  printed.titles.length = 0
  printed.reports.length = 0
})

describe('generateCategoriesPDF', () => {
  it('exports one document titled "Categories Analysis Report"', () => {
    generateCategoriesPDF(ANALYSIS)
    expect(printed.titles).toStrictEqual(['Categories Analysis Report'])
  })

  it('exports the categories report of the analysis it was given', () => {
    generateCategoriesPDF(ANALYSIS)
    render(<>{printed.reports.at(0)}</>)
    expect(screen.getByText('Delivery')).toBeInTheDocument()
    expect(screen.getByText(/Last 30 days/)).toBeInTheDocument()
  })
})
