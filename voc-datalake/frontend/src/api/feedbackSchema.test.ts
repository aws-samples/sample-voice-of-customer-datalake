import { describe, it, expect } from 'vitest'
import { normalizeFeedbackItem, normalizeFeedbackItems } from './feedbackSchema'

function rawItem(overrides: Record<string, unknown> = {}): Record<string, unknown> {
  return {
    feedback_id: 'f1',
    source_id: 's1',
    source_platform: 'manual_import',
    source_channel: 'ui_test',
    brand_name: 'Acme',
    source_created_at: '2026-06-16T00:00:00Z',
    processed_at: '2026-06-16T01:00:00Z',
    original_text: 'Manual import review',
    original_language: 'en',
    category: 'app',
    journey_stage: 'usage',
    sentiment_label: 'positive',
    sentiment_score: 0.9,
    urgency: 'low',
    impact_area: 'tech',
    ...overrides,
  }
}

describe('normalizeFeedbackItem', () => {
  it('coerces a string sentiment_score to a number', () => {
    const item = normalizeFeedbackItem(rawItem({ sentiment_score: '0.9' }))
    expect(item.sentiment_score).toBeCloseTo(0.9, 10)
    expect(typeof item.sentiment_score).toBe('number')
    // The coerced value is now safe for numeric operations like .toFixed().
    expect(item.sentiment_score.toFixed(2)).toBe('0.90')
  })

  it('coerces a string rating to a number', () => {
    const item = normalizeFeedbackItem(rawItem({ rating: '5' }))
    expect(item.rating).toBe(5)
  })

  it('falls back to 0 for a non-numeric sentiment_score', () => {
    const item = normalizeFeedbackItem(rawItem({ sentiment_score: 'not-a-number' }))
    expect(item.sentiment_score).toBe(0)
  })

  it('leaves a null rating as undefined (so the UI shows an em dash, not 0)', () => {
    const item = normalizeFeedbackItem(rawItem({ rating: null }))
    expect(item.rating).toBeUndefined()
  })

  it('treats a missing rating as undefined', () => {
    const item = normalizeFeedbackItem(rawItem())
    expect(item.rating).toBeUndefined()
  })

  it('strips unknown DynamoDB-internal keys', () => {
    const item = normalizeFeedbackItem(rawItem({ pk: 'SOURCE#manual_import', gsi1pk: 'DATE#2026-06-16', ttl: 1813148029 }))
    expect(item).not.toHaveProperty('pk')
    expect(item).not.toHaveProperty('gsi1pk')
    expect(item).not.toHaveProperty('ttl')
  })

  it('keeps a numeric sentiment_score unchanged', () => {
    const item = normalizeFeedbackItem(rawItem({ sentiment_score: -0.75 }))
    expect(item.sentiment_score).toBe(-0.75)
  })

  it('preserves ingestion_method through normalization (#145)', () => {
    // Regression: the schema strips unknown keys, so a field missing from it
    // would be silently dropped at the API boundary even if persisted.
    const item = normalizeFeedbackItem(rawItem({ ingestion_method: 'csv_upload' }))
    expect(item.ingestion_method).toBe('csv_upload')
  })

  it('leaves ingestion_method undefined when the record does not carry it', () => {
    const item = normalizeFeedbackItem(rawItem())
    expect(item.ingestion_method).toBeUndefined()
  })
})

/** The optional text attributes (not `always` in shared/feedback_catalogue_fields.py) the item type carries. */
const OPTIONAL_TEXT_FIELDS = [
  'ingestion_method', 'source_url', 'normalized_text', 'subcategory', 'problem_summary',
  'problem_root_cause_hypothesis', 'direct_customer_quote', 'persona_name', 'persona_type',
  'category_source', 'author', 'title', 'updated_at',
] as const

describe('optional text attributes stored as NULL', () => {
  it.each(OPTIONAL_TEXT_FIELDS)('reads a null %s as absent, as a missing one, instead of failing the item', (field) => {
    const item = normalizeFeedbackItem(rawItem({ [field]: null }))
    expect(item[field]).toBeUndefined()
    expect(item.feedback_id).toBe('f1')
    // The same item as one without the attribute: the field reads undefined (as a caught field does), so the JSON the
    // app sends on (the Data Explorer editor) is the same too.
    expect(item).toStrictEqual({ ...normalizeFeedbackItem(rawItem()), [field]: undefined })
    expect(JSON.stringify(item)).toBe(JSON.stringify(normalizeFeedbackItem(rawItem())))
  })

  it.each(OPTIONAL_TEXT_FIELDS)('keeps a stored %s', (field) => {
    expect(normalizeFeedbackItem(rawItem({ [field]: 'stored text' }))[field]).toBe('stored text')
  })

  it('reads an item with every optional attribute null (an older item) whole, its required fields kept', () => {
    const nulls = Object.fromEntries(OPTIONAL_TEXT_FIELDS.map((field) => [field, null]))
    const item = normalizeFeedbackItem(rawItem({ ...nulls, rating: null }))
    const absent = Object.fromEntries(OPTIONAL_TEXT_FIELDS.map((field) => [field, undefined]))
    expect(item).toStrictEqual({ ...normalizeFeedbackItem(rawItem()), ...absent, rating: undefined })
    expect(item.original_text).toBe('Manual import review')
  })

  it('reads a list in which one item carries a null normalized_text, without failing the others', () => {
    const items = normalizeFeedbackItems([rawItem({ feedback_id: 'a', normalized_text: null }), rawItem({ feedback_id: 'b', normalized_text: 'Translated' })])
    expect(items.map((item) => [item.feedback_id, item.normalized_text])).toStrictEqual([['a', undefined], ['b', 'Translated']])
  })
})

describe('normalizeFeedbackItems', () => {
  it('normalizes every item in a list, coercing mixed string/number scores', () => {
    const items = normalizeFeedbackItems([
      rawItem({ feedback_id: 'a', sentiment_score: '0.9', rating: '5' }),
      rawItem({ feedback_id: 'b', sentiment_score: 0, rating: 4 }),
    ])
    expect(items.map((i) => i.sentiment_score)).toStrictEqual([0.9, 0])
    expect(items.map((i) => i.rating)).toStrictEqual([5, 4])
  })
})

describe('dimensions, tags and policy fields', () => {
  it('keeps dimensions, their sources, tags, author/title and a known pii policy', () => {
    const item = normalizeFeedbackItem(rawItem({
      dimensions: { product: 'app', bad: 3 }, dimension_sources: { product: 'ai' },
      tags: ['vip', ''], author: 'Ana', title: 'Login', pii_policy: 'redact',
    }))
    expect(item.dimensions).toStrictEqual({ product: 'app' })
    expect(item.dimension_sources).toStrictEqual({ product: 'ai' })
    expect([item.tags, item.author, item.title]).toStrictEqual([['vip'], 'Ana', 'Login'])
    expect(item.pii_policy).toBe('redact')
  })

  it('reads empty maps, empty tags and an unknown policy as absent', () => {
    const item = normalizeFeedbackItem(rawItem({ dimensions: {}, tags: [], pii_policy: 'secret' }))
    expect([item.dimensions, item.tags, item.pii_policy]).toStrictEqual([undefined, undefined, undefined])
  })
})

describe('the change stamp', () => {
  it('keeps updated_at, which the Data Explorer editor sends back (a stale save is a 409)', () => {
    const item = normalizeFeedbackItem({ feedback_id: 'f1', updated_at: '2026-11-01T00:00:00+00:00' })
    expect(item.updated_at).toBe('2026-11-01T00:00:00+00:00')
  })

  it('reads a missing or junk stamp as absent (an item never edited)', () => {
    expect(normalizeFeedbackItem({ feedback_id: 'f1' }).updated_at).toBeUndefined()
    expect(normalizeFeedbackItem({ feedback_id: 'f1', updated_at: 7 }).updated_at).toBeUndefined()
  })
})
