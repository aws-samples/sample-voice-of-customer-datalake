/**
 * The Marketplace product ids (marketplace-product-ids.ts, 8.00.00 security): every Marketplace-listed model the app
 * subscribes to has its id, so no Subscribe grant has to fall back to every product; an unknown model fails the synth.
 */
import { describe, expect, it } from 'vitest';

import { byCodeUnit } from './compare';
import {
  AGENT_ONLY_MODEL_IDS, ALLOWED_MODEL_IDS, IMAGE_MODEL_ID, IMAGE_MODEL_MARKETPLACE_PRODUCT_ID, toFoundationModelId,
} from './model-allowlist';
import { MARKETPLACE_PRODUCT_IDS, marketplaceProductIdsOf, marketplaceSubscriptionStatements } from './marketplace-product-ids';
import { WEB_SEARCH_MODELS } from './web-search-models';

describe('MARKETPLACE_PRODUCT_IDS', () => {
  it('lists every allowlisted, agents-only, web search and image model, and nothing else', () => {
    const subscribed = [...ALLOWED_MODEL_IDS, ...AGENT_ONLY_MODEL_IDS, ...WEB_SEARCH_MODELS, IMAGE_MODEL_ID]
      .map(toFoundationModelId);
    expect([...MARKETPLACE_PRODUCT_IDS.keys()].sort(byCodeUnit)).toStrictEqual([...new Set(subscribed)].sort(byCodeUnit));
  });

  it('holds product ids of the Marketplace shape, each listing once', () => {
    const ids = [...MARKETPLACE_PRODUCT_IDS.values()];
    expect(ids.filter((id) => !/^prod-[a-z0-9]{13}$/.test(id))).toStrictEqual([]);
    expect(new Set(ids).size).toBe(ids.length);
  });

  it('keeps the image model\'s id the one the API stack has granted since #274', () => {
    expect(MARKETPLACE_PRODUCT_IDS.get(IMAGE_MODEL_ID)).toBe(IMAGE_MODEL_MARKETPLACE_PRODUCT_ID);
  });
});

describe('marketplaceProductIdsOf', () => {
  it('reads an inference-profile id as its foundation model, deduplicated, in order', () => {
    expect(marketplaceProductIdsOf(['global.anthropic.claude-fable-5-2', 'anthropic.claude-fable-5-2', 'openai.gpt-5.5']))
      .toStrictEqual(['prod-m733do2vrmi3o', 'prod-indw4nwkcsyua']);
  });

  it('refuses a model with no listed id', () => {
    expect(() => marketplaceProductIdsOf(['anthropic.claude-unknown-9'])).toThrow(/has no AWS Marketplace product id/);
  });
});

describe('marketplaceSubscriptionStatements', () => {
  // `ForAnyValue`, the Bedrock guide's documented form, on purpose (the PR #606 review, cdk-07 #2: why it is not
  // `ForAllValues` is in marketplaceSubscriptionStatements' comment; change both together once AWS documents the
  // shape of the subscription Bedrock makes as the caller).
  it('conditions Subscribe on the product ids and keeps ViewSubscriptions apart', () => {
    const [view, subscribe] = marketplaceSubscriptionStatements(['prod-aaaaaaaaaaaaa']).map((s) => s.toStatementJson());
    expect(view).toStrictEqual({ Action: 'aws-marketplace:ViewSubscriptions', Effect: 'Allow', Resource: '*' });
    expect(subscribe).toStrictEqual({
      Action: 'aws-marketplace:Subscribe', Effect: 'Allow', Resource: '*',
      Condition: { 'ForAnyValue:StringEquals': { 'aws-marketplace:ProductId': ['prod-aaaaaaaaaaaaa'] } },
    });
  });

  it('refuses an empty product list, which would subscribe to nothing named', () => {
    expect(() => marketplaceSubscriptionStatements([])).toThrow(/at least one product id/);
  });
});
