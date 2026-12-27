/**
 * @fileoverview The Problem Analysis tree as the header totals and the PDF export read it: totals across
 * categories, the export's labelled shape (a problem's count named itemCount, resolved always a boolean),
 * and the "N problems" line that says when the server listed only the largest.
 */
import { describe, expect, it } from 'vitest'
import { at } from '@test/defined'
import { problemsLine, toPDFCategories, treeTotals } from './problemGrouping'
import type { CategoryGroup, ProblemGroup } from '../../api/problemsApi'

function problemGroup(overrides: Partial<ProblemGroup> = {}): ProblemGroup {
  return {
    problem: 'Bag arrived late',
    similarProblems: ['Luggage was delayed'],
    similarCount: 2,
    rootCause: 'Tight connection times',
    count: 5,
    avgSentiment: -0.4,
    urgentCount: 1,
    sentimentCounts: { negative: 5 },
    sampleIds: ['f1'],
    ...overrides,
  }
}

function tree(): CategoryGroup[] {
  return [
    {
      category: 'baggage',
      totalItems: 9,
      urgentCount: 2,
      subcategories: [{
        subcategory: 'delayed_bags',
        problemCount: 7,
        totalItems: 9,
        urgentCount: 2,
        problems: [problemGroup(), problemGroup({ problem: 'Bag lost', rootCause: null, count: 4, resolved: true })],
      }],
    },
    {
      category: 'billing',
      totalItems: 4,
      urgentCount: 0,
      subcategories: [{ subcategory: 'refunds', problemCount: 3, totalItems: 4, urgentCount: 0, problems: [] }],
    },
  ]
}

const labels = {
  category: (id: string) => `Category ${id}`,
  subcategory: (id: string, parent?: string) => `${parent ?? 'none'} / ${id}`,
}

/** The export's category at `index` of the fixture tree. */
const pdfCategory = (index: number) => at(toPDFCategories(tree(), labels), index)
/** The baggage category's one subcategory, as exported. */
const baggageSubcategory = () => at(pdfCategory(0).subcategories, 0)

describe('treeTotals', () => {
  it('adds up subcategories, problems, reviews and urgent reviews across every category', () => {
    expect(treeTotals(tree())).toStrictEqual({ subcategories: 2, problems: 10, reviews: 13, urgent: 2 })
  })

  it('is all zeros for an empty tree', () => {
    expect(treeTotals([])).toStrictEqual({ subcategories: 0, problems: 0, reviews: 0, urgent: 0 })
  })
})

describe('toPDFCategories', () => {
  it('labels the names and keeps each subcategory\'s full problem count', () => {
    const baggage = pdfCategory(0)
    expect(baggage.category).toBe('Category baggage')
    expect(baggageSubcategory().subcategory).toBe('baggage / delayed_bags')
    expect(baggageSubcategory().problemCount).toBe(7)
  })

  it('names a problem\'s review count itemCount and marks an unresolved one false', () => {
    expect(at(baggageSubcategory().problems, 0)).toStrictEqual({
      problem: 'Bag arrived late',
      similarCount: 2,
      rootCause: 'Tight connection times',
      itemCount: 5,
      avgSentiment: -0.4,
      urgentCount: 1,
      resolved: false,
    })
  })

  it('marks a resolved problem so the PDF can annotate it', () => {
    expect(at(baggageSubcategory().problems, 1).resolved).toBe(true)
  })

  it('keeps a category whose subcategory lists no problems', () => {
    expect(pdfCategory(1)).toStrictEqual({
      category: 'Category billing',
      totalItems: 4,
      urgentCount: 0,
      subcategories: [{ subcategory: 'billing / refunds', totalItems: 4, problemCount: 3, urgentCount: 0, problems: [] }],
    })
  })
})

describe('problemsLine', () => {
  it.each([
    ['says how many were listed when the server left out a tail', 12, 3, '12 problems (largest 3 listed)'],
    ['gives only the count when every problem is listed', 2, 2, '2 problems'],
    ['never counts fewer problems than are listed', 1, 3, '3 problems'],
    ['writes large counts with the report\'s digit grouping', 1234, 2, '1,234 problems (largest 2 listed)'],
  ])('%s', (_title, problemCount, listed, line) => {
    expect(problemsLine({ problemCount, problems: Array.from({ length: listed }, (_, i) => i) })).toBe(line)
  })
})
