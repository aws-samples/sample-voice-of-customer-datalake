import { describe, expect, it } from 'vitest';
import { summarizeFeedback, toFeedbackSource } from './feedback-shape.js';

const STORED_OVERRIDE = {
  previous_category: 'delivery',
  previous_subcategory: 'late',
  by_sub: 'sub-secret',
  by_username: 'ada',
  at: '2026-01-01T00:00:00Z',
};
const PUBLIC_OVERRIDE = {
  previous_category: 'delivery',
  previous_subcategory: 'late',
  by_username: 'ada',
  at: '2026-01-01T00:00:00Z',
};

describe('category_override on source cards', () => {
  it('never carries the editor\'s Cognito subject to the SPA', () => {
    const card = toFeedbackSource({ feedback_id: 'f1', category: 'billing', category_override: STORED_OVERRIDE });
    expect(card).toStrictEqual({ feedback_id: 'f1', category: 'billing', category_override: PUBLIC_OVERRIDE });
    expect(JSON.stringify(card)).not.toContain('sub-secret');
  });

  it('drops a malformed override instead of passing it through', () => {
    expect(toFeedbackSource({ feedback_id: 'f1', category_override: 'junk' })).toStrictEqual({ feedback_id: 'f1' });
    expect(toFeedbackSource({ feedback_id: 'f1', category_override: ['x'] })).toStrictEqual({ feedback_id: 'f1' });
  });
});

describe('updated_by on source cards', () => {
  it('carries the editor kind, never the Cognito subject', () => {
    const card = toFeedbackSource({
      feedback_id: 'f1', updated_by: { sub: 'sub-secret', kind: 'admin' }, change_reason: 'category_edit',
    });
    expect(card).toStrictEqual({ feedback_id: 'f1', updated_by: { kind: 'admin' }, change_reason: 'category_edit' });
    expect(JSON.stringify(card)).not.toContain('sub-secret');
  });

  it('drops a malformed stamp', () => {
    expect(toFeedbackSource({ feedback_id: 'f1', updated_by: 'sub-secret' })).toStrictEqual({ feedback_id: 'f1' });
  });
});

describe('the dates a model reads (7.614.00: the chat called review dates "imported on")', () => {
  it('names the review date and the import date each by what it is, never by the stored keys', () => {
    const summary = summarizeFeedback({
      feedback_id: 'f1', source_created_at: '2026-03-02T10:00:00Z', date: '2026-12-17', original_text: 'Late again',
    });
    expect(summary).toStrictEqual({
      feedback_id: 'f1', review_date: '2026-03-02T10:00:00Z', imported_on: '2026-12-17', original_text: 'Late again',
    });
  });

  it('leaves a date the record lacks out', () => {
    expect(summarizeFeedback({ feedback_id: 'f1', date: '2026-12-17' }))
      .toStrictEqual({ feedback_id: 'f1', imported_on: '2026-12-17' });
  });
});
