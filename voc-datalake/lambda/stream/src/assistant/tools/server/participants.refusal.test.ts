/**
 * The assistant's `list_participant_lists` reads `GET /participants/lists` as the caller, and the deployment's
 * participants are an administrator's to read (the owner's privacy fix, 12-02: lambda/shared/participants_access.py).
 * A non-administrator's assistant gets the engagement API's 403, and the tool says why, in the API's own words, as
 * `not_permitted` (internal-api.ts statusError): the model can tell the person, never invent an empty list.
 */
import type { InvocationResponse } from '@aws-sdk/client-lambda';
import { describe, expect, it, vi } from 'vitest';
import { createInternalApiInvoker } from '../internal-api.js';
import { fakeContext, fakeDeps, serverTool } from '../test-fixtures.js';

const REFUSAL = 'Participants are shared across the deployment, so only an administrator can see people, lists and asks.';
const MEMBER = { sub: 'user-sub', 'cognito:groups': 'users', 'cognito:username': 'user-1' };

function engagementAnswers(statusCode: number, body: unknown): InvocationResponse {
  return { StatusCode: 200, Payload: new TextEncoder().encode(JSON.stringify({ statusCode, body: JSON.stringify(body) })) };
}

describe('list_participant_lists for a non-administrator', () => {
  it("reports the API's refusal in its words, not an empty list", async () => {
    const send = vi.fn(() => Promise.resolve(engagementAnswers(403, { success: false, error: REFUSAL })));
    const invoke = createInternalApiInvoker({ send }, { engagement: 'voc-engagement-api' });
    const tool = serverTool(fakeDeps({}, { invoke }), 'list_participant_lists');
    await expect(tool.execute({}, fakeContext('dashboard', {}, { claims: MEMBER }))).rejects.toMatchObject({
      code: 'not_permitted',
      message: `Not permitted — the signed-in user does not have access to this: ${REFUSAL}`,
    });
  });
});
