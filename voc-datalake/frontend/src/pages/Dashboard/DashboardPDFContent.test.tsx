import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { feedbackItem } from '../Categories/categories-fixtures'
import DashboardPDFContent, { type DashboardPDFProps } from './DashboardPDFContent'

function makeProps(overrides: Partial<DashboardPDFProps> = {}): DashboardPDFProps {
  return {
    timeRange: 'Last 7 days',
    totalFeedback: 1234,
    avgSentiment: 0.45,
    urgentCount: 7,
    sourcesCount: 3,
    dailyTotals: [{ date: '2026-06-01', count: 10 }],
    sentimentBreakdown: [{ name: 'positive', value: 60 }],
    categoryBreakdown: [{ name: 'delivery', value: 12 }],
    sourceBreakdown: [{ name: 'webscraper', value: 20 }],
    urgentItems: [],
    ...overrides,
  }
}

describe('DashboardPDFContent', () => {
  it('renders the total feedback metric', () => {
    render(<DashboardPDFContent {...makeProps()} />)
    expect(screen.getByText('Total Feedback')).toBeInTheDocument()
    expect(screen.getByText('1,234')).toBeInTheDocument()
  })

  it('formats average sentiment to two signed decimals, like the app', () => {
    render(<DashboardPDFContent {...makeProps({ avgSentiment: 0.4567 })} />)
    expect(screen.getByText('Avg Sentiment')).toBeInTheDocument()
    expect(screen.getByText('+0.46')).toBeInTheDocument()
  })

  it('renders the urgent issues count', () => {
    render(<DashboardPDFContent {...makeProps({ urgentCount: 9 })} />)
    expect(screen.getByText('Urgent Issues')).toBeInTheDocument()
    expect(screen.getByText('9')).toBeInTheDocument()
  })

  it('renders category breakdown entries', () => {
    render(<DashboardPDFContent {...makeProps({ categoryBreakdown: [{ name: 'shipping', value: 42 }] })} />)
    expect(screen.getByText('Shipping')).toBeInTheDocument()
    expect(screen.getByText('42')).toBeInTheDocument()
  })

  it('renders the selected time range', () => {
    render(<DashboardPDFContent {...makeProps({ timeRange: 'Last 30 days' })} />)
    expect(screen.getByText(/Last 30 days/)).toBeInTheDocument()
  })

  it.each([
    [0.45, '#007038'],
    [-0.45, '#bd1c3a'],
    [0, '#4a464f'],
  ])('prints an average sentiment of %s in %s', (avgSentiment, color) => {
    render(<DashboardPDFContent {...makeProps({ avgSentiment })} />)
    expect(screen.getByText('Avg Sentiment')).toHaveStyle({ color })
  })

  it('draws the volume trend oldest day first, labelling its first and last day', () => {
    const dailyTotals = [{ date: '2026-06-03', count: 4 }, { date: '2026-06-01', count: 0 }, { date: '2026-06-02', count: 8 }]
    render(<DashboardPDFContent {...makeProps({ dailyTotals })} />)
    expect(screen.getByText('Feedback Volume Trend')).toBeInTheDocument()
    expect(screen.getByText('2026-06-01')).toBeInTheDocument()
    expect(screen.getByText('2026-06-03')).toBeInTheDocument()
    expect(screen.queryByText('2026-06-02')).not.toBeInTheDocument()
  })

  it('leaves the volume trend out when there are no days', () => {
    render(<DashboardPDFContent {...makeProps({ dailyTotals: [] })} />)
    expect(screen.queryByText('Feedback Volume Trend')).not.toBeInTheDocument()
  })

  it("prints each sentiment's share of the total", () => {
    render(<DashboardPDFContent {...makeProps({ sentimentBreakdown: [{ name: 'positive', value: 3 }, { name: 'negative', value: 1 }] })} />)
    expect(screen.getByText('75.0%')).toBeInTheDocument()
    expect(screen.getByText('25.0%')).toBeInTheDocument()
  })

  it('prints a 0 share for every sentiment when none was counted', () => {
    render(<DashboardPDFContent {...makeProps({ sentimentBreakdown: [{ name: 'neutral', value: 0 }] })} />)
    expect(screen.getByText('0.0%')).toBeInTheDocument()
  })

  it('leaves the urgent issues section out when there are none', () => {
    render(<DashboardPDFContent {...makeProps({ urgentItems: [] })} />)
    expect(screen.getAllByText('Urgent Issues')).toHaveLength(1)
  })

  it('lists each urgent issue with its source, category, text and problem', () => {
    const urgentItems = [feedbackItem({ source_platform: 'webscraper', category: 'delivery', original_text: 'Parcel lost twice',
      problem_summary: 'Courier loses parcels' })]
    render(<DashboardPDFContent {...makeProps({ urgentItems })} />)
    expect(screen.getAllByText('Urgent Issues')).toHaveLength(2)
    expect(screen.getByText('webscraper • delivery')).toBeInTheDocument()
    expect(screen.getByText('Parcel lost twice')).toBeInTheDocument()
    expect(screen.getByText('Problem: Courier loses parcels')).toBeInTheDocument()
  })

  it('cuts an urgent review past 200 characters and prints no problem line without one', () => {
    render(<DashboardPDFContent {...makeProps({ urgentItems: [feedbackItem({ original_text: 'b'.repeat(250) })] })} />)
    expect(screen.getByText(`${'b'.repeat(200)}…`)).toBeInTheDocument()
    expect(screen.queryByText(/^Problem:/)).not.toBeInTheDocument()
  })
})
