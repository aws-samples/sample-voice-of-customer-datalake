/**
 * @fileoverview Exporting the Problem Analysis tree prints a document titled "Problem Analysis Report"
 * that carries the tree the page passed in, from a hidden print frame (utils/printUtils).
 */
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { generateProblemAnalysisPDF } from './problemAnalysisPdfGenerator'
import type { ProblemAnalysisPDFProps } from './ProblemAnalysisPDFContent'

/** jsdom loads an attached frame at once and its `print` only logs "Not implemented": the spec never lets it load. */
function holdFrameLoad(event: Event) {
  if (event.target instanceof HTMLIFrameElement) event.stopImmediatePropagation()
}

const REPORT: ProblemAnalysisPDFProps = {
  timeRange: 'Last 30 days',
  resolvedLabel: 'Resolved',
  categories: [{
    category: 'Check-in',
    totalItems: 3,
    urgentCount: 1,
    subcategories: [{
      subcategory: 'Kiosk errors',
      problemCount: 1,
      totalItems: 3,
      urgentCount: 1,
      problems: [{ problem: 'Kiosk froze mid check-in', similarCount: 0, rootCause: null, itemCount: 3, avgSentiment: -0.7, urgentCount: 1 }],
    }],
  }],
}

/** The print document of the one frame the export attached. */
function printedDocument(): string {
  const frame = document.body.querySelector('iframe')
  if (frame === null) throw new Error('expected a print frame to be attached')
  return frame.srcdoc
}

describe('generateProblemAnalysisPDF', () => {
  beforeEach(() => {
    document.addEventListener('load', holdFrameLoad, true)
  })

  afterEach(() => {
    document.removeEventListener('load', holdFrameLoad, true)
    for (const frame of document.body.querySelectorAll('iframe')) frame.remove()
  })

  it('titles the print document "Problem Analysis Report"', () => {
    generateProblemAnalysisPDF(REPORT)
    expect(printedDocument()).toContain('<title>Problem Analysis Report</title>')
  })

  it('prints the tree the page passed in', () => {
    generateProblemAnalysisPDF(REPORT)
    const html = printedDocument()
    expect(html).toContain('Check-in')
    expect(html).toContain('Kiosk froze mid check-in')
  })
})
