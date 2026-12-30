/**
 * The AWS Marketplace product id of every Marketplace-listed Bedrock model this app subscribes to, and the one way
 * the app grants the Marketplace pair a model's subscription needs (8.00.00 security, L1).
 *
 * `aws-marketplace:Subscribe` has no resource type, so it is granted on `"*"`; without a condition it lets the role
 * subscribe the account to ANY Marketplace product. The Bedrock model-access guide documents
 * `aws-marketplace:ProductId` as the condition key that holds it to named models, "for the aws-marketplace:Subscribe
 * action only" (https://docs.aws.amazon.com/bedrock/latest/userguide/model-access.html#model-access-permissions), and
 * the Service Authorization Reference lists no condition key for ViewSubscriptions (a read-only List action), so that
 * one stays on `"*"` unconditioned, in a statement of its own.
 *
 * Sources of the ids: each model's "Marketplace product ID" on its model card in "Models at a glance"
 * (https://docs.aws.amazon.com/bedrock/latest/userguide/model-cards.html, read 2026-12-28), and for Stable Image Core
 * the table of https://docs.aws.amazon.com/bedrock/latest/userguide/model-access-product-ids.html. A model added to
 * the allowlist, the agents-only list or the web search models without its id here fails the synth
 * ({@link marketplaceProductIdsOf}) and marketplace-product-ids.test.ts.
 */
import * as iam from 'aws-cdk-lib/aws-iam';

import { IMAGE_MODEL_ID, IMAGE_MODEL_MARKETPLACE_PRODUCT_ID, toFoundationModelId } from './model-allowlist';

/** Foundation-model id (no `global.` prefix) → its Marketplace product id. */
export const MARKETPLACE_PRODUCT_IDS: ReadonlyMap<string, string> = new Map([
  ['anthropic.claude-opus-5-5', 'prod-e5xo6z26ie45g'],
  ['anthropic.claude-sonnet-5-5', 'prod-pjfguoisodbd6'],
  ['anthropic.claude-sonnet-5', 'prod-4ezhkeia6k2cs'],
  ['anthropic.claude-sonnet-4-6', 'prod-ffvjxvh4ltq64'],
  ['anthropic.claude-opus-5', 'prod-if5d653ow7ehg'],
  ['anthropic.claude-opus-4-8', 'prod-bk5rjg4eo2pke'],
  ['anthropic.claude-haiku-5-5', 'prod-6cyn7tgqazjhu'],
  ['anthropic.claude-haiku-4-5-20251001-v1:0', 'prod-xdkflymybwmvi'],
  ['anthropic.claude-fable-5-2', 'prod-m733do2vrmi3o'],
  ['openai.gpt-5.6-luna', 'prod-bpeu2ptegwjfa'],
  ['openai.gpt-5.6-terra', 'prod-oxu3iqwrwktjm'],
  ['openai.gpt-5.6-sol', 'prod-k5bywj2464j7c'],
  ['openai.gpt-5.5', 'prod-indw4nwkcsyua'],
  ['openai.gpt-5.4', 'prod-3bbohv3635iau'],
  [IMAGE_MODEL_ID, IMAGE_MODEL_MARKETPLACE_PRODUCT_ID],
]);

/**
 * The product ids of `modelIds` (inference-profile or foundation ids), deduplicated, in the order given. Throws for a
 * model with no listed id: a Subscribe it could not name would have to go back to every product.
 */
export function marketplaceProductIdsOf(modelIds: readonly string[]): string[] {
  const ids = modelIds.map((modelId) => {
    const productId = MARKETPLACE_PRODUCT_IDS.get(toFoundationModelId(modelId));
    if (productId === undefined) {
      throw new Error(`${modelId} has no AWS Marketplace product id in lib/utils/marketplace-product-ids.ts: add it `
        + 'from the model card ("Marketplace product ID")');
    }
    return productId;
  });
  return [...new Set(ids)];
}

/**
 * The two statements a Marketplace model subscription needs: ViewSubscriptions on `"*"` (no condition key exists),
 * and Subscribe on `"*"` held by `aws-marketplace:ProductId` to `productIds`. `sids`, when given, names them.
 *
 * Why `ForAnyValue` stays (the PR #606 review, cdk-07 #2, checked 2026-12-30): the key is multivalued
 * (`ArrayOfString` in the Service Authorization Reference, whose Subscribe row itself lists no condition key), so a
 * Subscribe naming an allowed id together with another would pass. `ForAllValues:StringEquals` with
 * `Null: {aws-marketplace:ProductId: false}` would close that, but only if the subscription Bedrock makes AS THE CALLER
 * on a model's first InvokeModel (a request this app never builds: it has no Subscribe call of its own) carries the
 * key, with exactly that model's id. Neither the Bedrock model-access guide (model-access.html, "Grant IAM permissions
 * ... with a product ID", whose only example is `ForAnyValue`) nor the Marketplace buyer guide documents that request's
 * shape, and nothing here can try it without AWS: a condition it failed would leave a fresh account's first image (or
 * Fable) call denied, which no synth or test catches. So the documented form stays, held to the agreed models' ids;
 * the residual reach is a Subscribe that also names an allowed id, by one of the few roles that hold this grant (the
 * image model's callers and probe, the agreement and Fable custom resources). Tighten it once AWS documents the shape.
 */
export function marketplaceSubscriptionStatements(
  productIds: readonly string[], sids?: { readonly view: string; readonly subscribe: string },
): iam.PolicyStatement[] {
  if (productIds.length === 0) throw new Error('A Marketplace Subscribe grant needs at least one product id');
  return [
    new iam.PolicyStatement({ sid: sids?.view, actions: ['aws-marketplace:ViewSubscriptions'], resources: ['*'] }),
    new iam.PolicyStatement({
      sid: sids?.subscribe,
      actions: ['aws-marketplace:Subscribe'],
      resources: ['*'],
      conditions: { 'ForAnyValue:StringEquals': { 'aws-marketplace:ProductId': [...productIds] } },
    }),
  ];
}
