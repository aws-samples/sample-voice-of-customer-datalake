/**
 * (7.617.00) Fable 5.2's price, read from the AWS Price List at deploy, in the engineering runtime's stack
 * (VocProcessingStack, beside the retention resource and made exactly where it is: some native role granted Fable, not
 * under `-c inferenceScope=eu`, the engineering agents on). It closes 7.614.00's Known gap "Fable's price is a fixed
 * read of 2026-12-17"; docs/autonomous-engineering.md "Its price".
 *
 * A custom resource (lambda/custom_resources/fable_price/fable_price.py) reads Fable 5.2's global standard rows in the
 * stack's own region (one GetProducts on the Price List Query API, in us-east-1) and records them. Its record goes:
 *
 * - to the runtime, the start and the delivery functions as `ENGINEERING_MODEL_PRICE_READ`: the `runtime` attribute,
 *   the record without its `why`, so no text of the answer reaches their 4 KB environments (the same stack: the
 *   attribute itself), where caps.py `model_prices` raises Fable's default part by part to it: the default the floor,
 *   a read never lowers it nor prices a model of its own, and a `-c engineeringModelPrices` row wins over both
 *   (voc-lead's rulings, 12-18);
 * - to an SSM parameter, `/[<prefix>-]voc/engineering-fable/price-read`, beside the retention record, which the Agents
 *   API's readiness reads at request time (`ENGINEERING_FABLE_PRICE_PARAMETER`, the retention record's policy:
 *   engineering-fable-retention.ts `grantFableRetentionRecord`) and warns of when the read failed or raised input or
 *   output (a cache part raised alone, and a `-c engineeringModelPrices` row that sets Fable, are said in its pass);
 * - to the stack outputs: the record and the notice.
 *
 * It never fails a deploy: a refused or failed read, a region with no rows or an answer off its shape is recorded as
 * failed, with the last good read kept where the handler can read its own parameter. It runs again only when one of
 * its properties changes: the release (the platform version) or a new `-c modelAgreementRetry=<value>` (voc-lead's
 * ruling 2); never on every deploy, so the templates stay stable. It knows neither Fable's default nor a
 * `-c engineeringModelPrices` row: what the runtime counts is readiness's `fable_price` check to say.
 *
 * Least privilege: the handler's own role alone holds `pricing:GetProducts` (no resource-level permission: `*`, held to
 * the endpoint it calls, us-east-1, by `aws:RequestedRegion`); it also holds `ssm:GetParameter` on its record, which
 * the Agents API's role reads too. Pay per use: two invocations each time it runs (the provider's framework function
 * and the handler); the Price List API has no charge.
 */
import * as path from 'path';

import * as cdk from 'aws-cdk-lib';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as ssm from 'aws-cdk-lib/aws-ssm';
import * as cr from 'aws-cdk-lib/custom-resources';
import type { Construct } from 'constructs';

import { appVersion } from '../utils/connector-version';
import { acknowledgeNag } from '../utils/nag-ack';
import { cdkCustomResourceSuppressions } from '../utils/nag-suppressions';
import { lambdaLogGroup } from './core-auth';
import {
  agreementRetry, FABLE_MODEL_ID, fablePriceParameterName, fableRetentionApplies,
} from './engineering-fable-retention';

/** The resource's own type. */
export const FABLE_PRICE_TYPE = 'Custom::FablePrice';
/** The environment variable the runtime reads it as (lambda/engineering/runtime/caps.py MODEL_PRICE_READ_ENV). */
const PRICE_READ_ENV = 'ENGINEERING_MODEL_PRICE_READ';
/** The Price List Query API's endpoint the handler calls. */
const PRICING_REGION = 'us-east-1';
/** The handler's own directory (only it ships). */
const HANDLER_DIR = path.join(__dirname, '../../lambda/custom_resources/fable_price');

export interface FablePriceProps {
  /** The owning stack's prefix-aware `uniqueName()`. */
  readonly uniqueName: (baseName: string) => string;
  /** The connections' parameter path (`/[<prefix>-]voc/engineering/`). */
  readonly parameterPrefix: string;
  /**
   * The agent roles (engineering-runtime.ts AGENT_ROLES): the resource exists only where one native role runs
   * Fable.
   */
  readonly roles: readonly string[];
}

/** The handler's grants (the module header): the Price List read at its endpoint, and its own record's read. */
function grantPriceRead(handler: lambda.Function, recordName: string): void {
  const stack = cdk.Stack.of(handler);
  handler.addToRolePolicy(new iam.PolicyStatement({
    sid: 'FablePriceListRead', actions: ['pricing:GetProducts'], resources: ['*'],
    conditions: { StringEquals: { 'aws:RequestedRegion': PRICING_REGION } },
  }));
  // (by name, not the parameter's own ARN: the parameter takes the resource's record, which waits for this handler)
  handler.addToRolePolicy(new iam.PolicyStatement({
    sid: 'FablePriceRecordRead', actions: ['ssm:GetParameter'],
    resources: [stack.formatArn({
      service: 'ssm', resource: 'parameter', resourceName: recordName.slice(1),
      arnFormat: cdk.ArnFormat.SLASH_RESOURCE_NAME,
    })],
  }));
  acknowledgeNag(handler, [{
    id: 'AwsSolutions-IAM5',
    reason: 'pricing:GetProducts has no resource-level permission: the Price List is public price data, read at its '
      + 'us-east-1 endpoint alone; this one role holds it, attached to this one handler',
    findings: ['Resource::*'],
  }]);
}

/**
 * The resource (the module header) in `scope`'s stack: its handler, provider, custom resource, record and outputs.
 * Returns the runtime's environment: `ENGINEERING_MODEL_PRICE_READ`, the record without its `why` (the handler's
 * `runtime` attribute, a token); nothing, and no resource, where the retention resource does not apply
 * (engineering-fable-retention.ts `fableRetentionApplies`).
 */
export function addFablePrice(scope: Construct, props: FablePriceProps): Record<string, string> {
  if (!fableRetentionApplies(scope, props.roles)) return {};
  const stack = cdk.Stack.of(scope);
  const recordName = fablePriceParameterName(props.parameterPrefix);
  const retry = agreementRetry(scope);
  const handler = new lambda.Function(scope, 'FablePriceLambda', {
    functionName: props.uniqueName('voc-fable-price'),
    runtime: lambda.Runtime.PYTHON_3_15,
    architecture: lambda.Architecture.ARM_64,
    handler: 'fable_price.handler',
    code: lambda.Code.fromAsset(HANDLER_DIR, { exclude: ['__pycache__', '*.pyc'] }),
    // (2 minutes: fable_price.py TIMEOUT_SECONDS; no page starts without the time for it and the record's read,
    // NEEDS_SECONDS)
    timeout: cdk.Duration.minutes(2),
    description: 'Reads Fable 5.2\'s Price List price in the stack\'s region for the engineering runtime',
    logGroup: lambdaLogGroup(stack, 'FablePriceLambdaLogs'),
  });
  grantPriceRead(handler, recordName);
  const provider = new cr.Provider(scope, 'FablePriceProvider', {
    onEventHandler: handler,
    logGroup: lambdaLogGroup(stack, 'FablePriceProviderLogs'),
  });
  acknowledgeNag(provider.node.findChild('framework-onEvent'), cdkCustomResourceSuppressions);
  const resource = new cdk.CustomResource(scope, 'FablePrice', {
    serviceToken: provider.serviceToken,
    resourceType: FABLE_PRICE_TYPE,
    properties: {
      region: stack.region,
      partition: stack.partition,
      model: FABLE_MODEL_ID,
      recordParameter: recordName,
      // (each release reads again; a new -c modelAgreementRetry=<value> too)
      release: appVersion(),
      ...(retry === undefined ? {} : { retry }),
    },
  });
  const record = resource.getAttString('record');
  new ssm.StringParameter(scope, 'FablePriceRecord', {
    parameterName: recordName,
    stringValue: record,
    description: 'Fable 5.2\'s Price List price as the deployment read it (the engineering runtime prices Fable at the '
      + 'higher of it and the default, unless a -c engineeringModelPrices row sets Fable)',
  });
  new cdk.CfnOutput(scope, 'FablePriceRead', {
    value: record,
    description: 'Fable 5.2\'s Price List price as read at the resource\'s last run (it runs again on a new release '
      + 'or a new -c modelAgreementRetry=<value>): status, why, lasting, region, published, prices (USD per million '
      + 'tokens)',
  });
  new cdk.CfnOutput(scope, 'FablePriceNotice', {
    value: resource.getAttString('notice'),
    description: 'What the Price List read found, or why it failed and the last good read kept, if any; '
      + 'readiness\'s Fable 5.2 price check says what to do',
  });
  return { [PRICE_READ_ENV]: resource.getAttString('runtime') };
}
