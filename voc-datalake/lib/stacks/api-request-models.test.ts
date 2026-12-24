/**
 * The widget's funnel beacons (`POST /feedback-forms/{form_id}/events`) take the submission's model since 7.556.00:
 * their strict model `FeedbackFormEvent` was folded into it, a resource back in VocApiStack. This holds the fold's
 * other side to the real model (api-request-models.ts `PUBLIC_BODY_MODELS`, the one the stack synthesizes), not its
 * pinned JSON: the submission's model refuses no body the strict one took.
 *
 * A body the strict model took is exactly `{event: <an object>, test?: <a string of at most 64, or null>}`, nothing
 * else. Draft 4 lets such a body through an object model with no top-level keyword but `properties` (no `anyOf`,
 * `oneOf`, `allOf`, `not`, `enum`, `dependencies`, `patternProperties` or `maxProperties` to refuse it), that
 * requires nothing, forbids no extra field, says nothing of `event`, and bounds `test` as the strict model did. So
 * those five facts of the real model are the rule, each its own assertion
 * (lambda/api/test/test_public_body_models_parity.py holds the handler to the strict model's refusals).
 */
import { describe, expect, it } from 'vitest';
import { z } from 'zod';

import { byCodeUnit } from '../utils/compare';
import { PUBLIC_BODY_MODELS } from './api-request-models';

/** The strict model's `test` (7.550.00's `FeedbackFormEvent`, word for word). */
const STRICT_TEST = { type: ['string', 'null'], maxLength: 64 };

const ModelSchema = z.object({
  required: z.array(z.string()).optional(),
  additionalProperties: z.unknown().optional(),
  properties: z.record(z.string(), z.unknown()),
});

describe("the beacons' model, the submission's since 7.556.00", () => {
  /** Parsed in each case, so a break that changes its shape fails at that case's own assertion, never at load. */
  const submission = () => ModelSchema.parse(PUBLIC_BODY_MODELS.FeedbackFormSubmission);

  it('is an object model with no top-level keyword but its properties (no anyOf, not, maxProperties…)', () => {
    const model: Record<string, unknown> = { ...PUBLIC_BODY_MODELS.FeedbackFormSubmission };
    expect(Object.keys(model).sort(byCodeUnit)).toStrictEqual(['properties', 'schema', 'title', 'type']);
    expect(model.type).toBe('object');
  });

  it('requires no field (a beacon has neither text nor answers)', () => {
    expect(submission().required ?? []).toStrictEqual([]);
  });

  it('forbids no extra field, so a beacon\'s event passes the top level', () => {
    expect(submission().additionalProperties).toBeUndefined();
  });

  it('says nothing of event: the handler judges it (feedback_form_handler.py _validated_event)', () => {
    expect(Object.keys(submission().properties)).not.toContain('event');
  });

  it("bounds a beacon's test token exactly as the strict model did", () => {
    expect(submission().properties.test).toStrictEqual(STRICT_TEST);
  });

  it("the public models are the submission's and the ballot's alone (the beacons' strict one is gone)", () => {
    expect(Object.keys(PUBLIC_BODY_MODELS).sort(byCodeUnit))
      .toStrictEqual(['BallotSubmission', 'FeedbackFormSubmission']);
  });
});
