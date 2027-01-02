/**
 * The document generator's read of the product sources is held to the keys it reads (voc-eval2's note on 7.194.00):
 * the deployment's `projects/{id}/product_docs/extracted/*` and a workspace's
 * `ws/{ws id}/projects/{id}/product_docs/extracted/*`, each by its own pattern, and an image under the deployment's
 * and a workspace's `raw/` (8.00.00: a workspace's image upload is sent by its extract as the deployment's). Never a pattern that starts with a wildcard, which reaches any prefix ending in `projects/…` and rests on no
 * other prefix of the bucket holding such a folder. The role decrypts with the memory recall's key through its table
 * grants' one statement (the recall's own `kms:Decrypt` is left out for it: `keyDecryptGranted`).
 */
import { describe, it, expect, beforeAll } from 'vitest';

import { roleStatements } from '../test-support/iam-statements';
import { apiTemplate } from '../test-support/api-stack-template';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';

beforeAll(() => {
  apiTemplate();
}, SYNTH_TIMEOUT_MS);

const WORKSPACE_ID = `ws_${'?'.repeat(26)}`;

function statementsOf(prefix: string) {
  const id = Object.keys(apiTemplate().findResources('AWS::IAM::Role')).find((logical) => logical.startsWith(prefix));
  expect(id).toBeDefined();
  return roleStatements(apiTemplate(), id ?? '').filter((s) => s.effect === 'Allow');
}

/** The object keys a serialized resource names (`…/key` in each `Fn::Join` on the bucket). */
const keysOf = (resource: string) => [...resource.matchAll(/"\/([^"]+)"/g)].map((match) => match[1]);

const productReads = () => statementsOf('DocumentGeneratorRole').filter((s) => s.resource.includes('/product_docs/'));

describe("the document generator's read of the product sources", () => {
  it("names exactly the deployment's and a workspace's extracted text and raw/, in one statement", () => {
    const reads = productReads();
    expect(reads.map((s) => s.actions)).toStrictEqual([['s3:GetObject']]);
    expect(keysOf(reads[0]?.resource ?? '')).toStrictEqual([
      'projects/*/product_docs/extracted/*',
      `ws/${WORKSPACE_ID}/projects/*/product_docs/extracted/*`,
      'projects/*/product_docs/raw/*',
      `ws/${WORKSPACE_ID}/projects/*/product_docs/raw/*`,
    ]);
  });

  it('starts no key with a wildcard', () => {
    const keys = productReads().flatMap((s) => keysOf(s.resource));
    expect(keys.length).toBeGreaterThan(0);
    expect(keys.filter((key) => /^[*?]/.test(key ?? ''))).toStrictEqual([]);
  });

  it("decrypts with the memory recall's own key through one statement, its table grants'", () => {
    // (the persona generator keeps the recall's own kms:Decrypt: the key that statement names is the memory table's)
    const recallKey = statementsOf('PersonaGeneratorRole')
      .filter((s) => s.actions.length === 1 && s.actions[0] === 'kms:Decrypt').map((s) => s.resource);
    expect(recallKey).toHaveLength(1);
    const decrypts = statementsOf('DocumentGeneratorRole').filter((s) => s.actions.includes('kms:Decrypt'));
    expect(decrypts.map((s) => [s.actions, s.resource]))
      .toStrictEqual([[['kms:Decrypt', 'kms:Encrypt', 'kms:GenerateDataKey'], recallKey[0]]]);
  });
});
