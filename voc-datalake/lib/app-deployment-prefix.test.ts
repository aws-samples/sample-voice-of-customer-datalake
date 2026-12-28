/**
 * What `-c deploymentPrefix=<p>` must actually achieve: two independent copies
 * of the platform coexisting in ONE account and region.
 *
 * `${base}-${account}-${region}` makes names unique across accounts but not
 * within one, so before this flag a second deploy either collided or — worse,
 * because it is silent — UPDATED the first deployment's stacks. Isolation is an
 * all-or-nothing property: one unprefixed name is one shared resource, and a
 * shared IAM wildcard is one deployment reaching into the other's ingestors. So
 * these assert the whole surface rather than samples of it.
 *
 * The companion guard is lib/app-baseline.test.ts, which proves the UNSET case
 * changes nothing.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

import { afterAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import { nameInventory } from './test-support/name-inventory';
import {
  BASELINE_PATH,
  cleanupAssemblyDirs,
  diagnostics,
  SynthFailure,
  synthApp,
  SYNTH_ACCOUNT,
  SYNTH_REGION,
  SYNTH_TIMEOUT_MS,
} from './test-support/synth-app';
import { byCodeUnit } from './utils/compare';
import { DESIGN_CAPTURE_FUNCTION_BASE_NAME } from './utils/function-names';
import { valueAt } from './test-support/guards';

/**
 * Short on purpose. The tightest budget in the app is the
 * `app_reviews_android` schedule rule: `voc-ingest-app_reviews_android-schedule`
 * plus `-<12-digit account>-us-east-1` is already 62 of the 64 characters
 * EventBridge allows, so only a ONE-character prefix fits with every plugin
 * enabled. That is the real number, and the length guard derives it rather than
 * trusting this comment.
 */
const PREFIX = 'b';

const BASE_STACK_IDS = [
  'VocApiStack',
  'VocCoreStack',
  'VocIngestionStack',
  'VocProcessingStack',
  'VocWebSearchStack',
];

const prefixed = synthApp({ deploymentPrefix: PREFIX });

// Both this assembly and the one the rejection case below throws away. Vitest
// kills its workers, so synth-app.ts's `process.on('exit')` hook never runs here.
afterAll(cleanupAssemblyDirs);

/**
 * The unprefixed names, read from the committed baseline instead of synthesized
 * a second time.
 *
 * A whole-app synth costs ~10s and a ~23 MB cloud assembly, and
 * lib/app-baseline.test.ts already proves the live no-prefix synth matches this
 * file name for name — so re-synthesizing it here would buy nothing and add a
 * fourth concurrent CDK subprocess to the run. Comparing against the committed
 * fingerprint is also the stronger statement: it maps the prefixed names onto
 * the names this repo produced BEFORE the flag existed. If a new resource is
 * added and the baseline is not regenerated, app-baseline.test.ts is the suite
 * that says so.
 */
const UNPREFIXED_NAMES = ((): Record<string, string[]> => {
  const parsed = z
    .object({ stacks: z.record(z.string(), z.object({ names: z.object({ physicalNames: z.array(z.string()) }) })) })
    .parse(JSON.parse(readFileSync(join(__dirname, '..', BASELINE_PATH), 'utf8')));
  return Object.fromEntries(
    Object.entries(parsed.stacks).map(([stack, { names }]) => [stack, names.physicalNames]),
  );
})();

describe('a prefixed deployment', () => {
  it('names its stacks distinctly from an unprefixed one, without adding a stack', () => {
    // Still five templates: a downstream packaging consumer accepts at most
    // five, and that ceiling is invisible to `cdk synth`.
    expect(prefixed.stackNames).toStrictEqual(BASE_STACK_IDS.map((id) => `${PREFIX}-${id}`).sort(byCodeUnit));
    expect(prefixed.stackNames).toHaveLength(5);
    expect(new Set(prefixed.stackNames)).not.toStrictEqual(new Set(BASE_STACK_IDS));
  });

  it('prefixes every physical resource name', () => {
    // Every name the unprefixed app produces must appear prefixed here — an
    // exhaustive mapping, so a resource that skipped the naming helper fails
    // this rather than going unexamined. That is the point: isolation is
    // all-or-nothing, and EventBridge rule names for instance are assembled by
    // hand in ingestion-stack.ts, not by any shared construct, so "changed the
    // helper" is not evidence that every name moved.
    for (const baseId of BASE_STACK_IDS) {
      // Presence BEFORE the filter: a stack id missing from the baseline would
      // otherwise throw "Cannot read properties of undefined (reading 'filter')"
      // instead of saying which stack the baseline does not know about.
      expect(Object.keys(UNPREFIXED_NAMES), `${baseId} is absent from ${BASELINE_PATH}`).toContain(baseId);
      const before = valueAt(UNPREFIXED_NAMES, baseId).filter((entry) => !isApiScopedName(entry));
      expect(before.length, `${baseId} has no baseline names to map`).toBeGreaterThan(0);
      const after = nameInventory(prefixed.template(`${PREFIX}-${baseId}`)).physicalNames
        .filter((entry) => !isApiScopedName(entry));
      expect(after, baseId).toStrictEqual(before.map((name) => insertPrefix(name)));
    }
  });

  it('places the prefix exactly here, against a hand-written expectation', () => {
    // The exhaustive mapping above compares production output against
    // insertPrefix(), which reimplements DeploymentNaming.prefixed() — so if the
    // placement rule is wrong, both sides are wrong identically and the
    // strongest assertion in this file passes anyway. These literals break that
    // circularity for the one rule that most needs pinning.
    //
    // The ingestion stack is the one to pin because it exercises every shape:
    // flat names, `/aws/lambda/...` log groups where the prefix must land on the
    // `voc` SEGMENT rather than in front of `/aws`, and a secret name whose own
    // base contains a slash (`voc-datalake/api-credentials`).
    expect(nameInventory(prefixed.template(`${PREFIX}-VocIngestionStack`)).physicalNames).toStrictEqual([
      // An AgentCore name takes letters, digits and `_` only (lib/utils/naming.ts agentCoreName), no account or region.
      'AWS::BedrockAgentCore::BrowserCustom Name = b_voc_web_reviews',
      'AWS::BedrockAgentCore::BrowserProfile Name = b_voc_web_reviews',
      'AWS::Events::Rule Name = b-voc-ingest-app_reviews_android-schedule-<AWS::AccountId>-<AWS::Region>',
      'AWS::Events::Rule Name = b-voc-ingest-app_reviews_ios-schedule-<AWS::AccountId>-<AWS::Region>',
      'AWS::Events::Rule Name = b-voc-ingest-github_issues-schedule-<AWS::AccountId>-<AWS::Region>',
      'AWS::Events::Rule Name = b-voc-ingest-web_reviews-schedule-<AWS::AccountId>-<AWS::Region>',
      'AWS::Events::Rule Name = b-voc-ingest-webscraper-schedule-<AWS::AccountId>-<AWS::Region>',
      'AWS::Lambda::Function FunctionName = b-voc-design-capture-<AWS::AccountId>-<AWS::Region>',
      'AWS::Lambda::Function FunctionName = b-voc-ingestor-app_reviews_android-<AWS::AccountId>-<AWS::Region>',
      'AWS::Lambda::Function FunctionName = b-voc-ingestor-app_reviews_ios-<AWS::AccountId>-<AWS::Region>',
      'AWS::Lambda::Function FunctionName = b-voc-ingestor-github_issues-<AWS::AccountId>-<AWS::Region>',
      'AWS::Lambda::Function FunctionName = b-voc-ingestor-s3_import-<AWS::AccountId>-<AWS::Region>',
      'AWS::Lambda::Function FunctionName = b-voc-ingestor-synthetic_reviews-<AWS::AccountId>-<AWS::Region>',
      'AWS::Lambda::Function FunctionName = b-voc-ingestor-web_reviews-<AWS::AccountId>-<AWS::Region>',
      'AWS::Lambda::Function FunctionName = b-voc-ingestor-webscraper-<AWS::AccountId>-<AWS::Region>',
      // Note `/aws/lambda/b-voc-…`, NOT `b-/aws/lambda/voc-…`.
      'AWS::Logs::LogGroup LogGroupName = /aws/lambda/b-voc-design-capture-<AWS::AccountId>-<AWS::Region>',
      'AWS::Logs::LogGroup LogGroupName = /aws/lambda/b-voc-ingestor-app_reviews_android-<AWS::AccountId>-<AWS::Region>',
      'AWS::Logs::LogGroup LogGroupName = /aws/lambda/b-voc-ingestor-app_reviews_ios-<AWS::AccountId>-<AWS::Region>',
      'AWS::Logs::LogGroup LogGroupName = /aws/lambda/b-voc-ingestor-github_issues-<AWS::AccountId>-<AWS::Region>',
      'AWS::Logs::LogGroup LogGroupName = /aws/lambda/b-voc-ingestor-s3_import-<AWS::AccountId>-<AWS::Region>',
      'AWS::Logs::LogGroup LogGroupName = /aws/lambda/b-voc-ingestor-synthetic_reviews-<AWS::AccountId>-<AWS::Region>',
      'AWS::Logs::LogGroup LogGroupName = /aws/lambda/b-voc-ingestor-web_reviews-<AWS::AccountId>-<AWS::Region>',
      'AWS::Logs::LogGroup LogGroupName = /aws/lambda/b-voc-ingestor-webscraper-<AWS::AccountId>-<AWS::Region>',
      'AWS::S3::Bucket BucketName = b-voc-import-<AWS::AccountId>-<AWS::Region>',
      'AWS::SQS::Queue QueueName = b-voc-ingest-schedule-dlq-<AWS::AccountId>-<AWS::Region>',
      'AWS::SQS::Queue QueueName = b-voc-processing-dlq-<AWS::AccountId>-<AWS::Region>',
      'AWS::SQS::Queue QueueName = b-voc-processing-queue-<AWS::AccountId>-<AWS::Region>',
      // The prefix lands on the leading `voc-datalake` segment, not on the
      // `api-credentials` one after the slash.
      'AWS::SecretsManager::Secret Name = b-voc-datalake/api-credentials-<AWS::AccountId>-<AWS::Region>',
    ]);
  });

  it('leaves API-Gateway-scoped names alone, since they share no cross-deployment namespace', () => {
    // The complement of the exhaustive check above, stated rather than merely
    // filtered out. An authorizer name is unique only within its own RestApi,
    // and each deployment has its own, so prefixing these would add churn
    // without preventing any collision. Asserted so the exemption stays a
    // decision instead of quietly widening.
    const exempt = nameInventory(prefixed.template(`${PREFIX}-VocApiStack`)).physicalNames
      .filter((entry) => isApiScopedName(entry));
    expect(exempt).toStrictEqual([
      'AWS::ApiGateway::Authorizer Name = voc-board-authorizer',
      'AWS::ApiGateway::Authorizer Name = voc-cognito-authorizer',
      'AWS::ApiGateway::Authorizer Name = voc-mcp-token-authorizer',
    ]);
  });

  it('prefixes the hand-written CloudFormation export, which is unique per account and region', () => {
    // The app's only manual exportName. It collides between two copies before
    // any resource name does, because CFN export names share one namespace.
    const coreExports = nameInventory(prefixed.template(`${PREFIX}-VocCoreStack`)).exportNames;
    expect(coreExports).toContain(`${PREFIX}-VocFrontendDomainName`);
    expect(coreExports).not.toContain('VocFrontendDomainName');
  });

  it('prefixes the automatic cross-stack exports too, by way of the stack name', () => {
    // CDK derives these from the stack name, so prefixing the stack id covers
    // all of them — assert it rather than assume it, since it is the mechanism
    // the whole stack-id change relies on.
    const autoExports = nameInventory(prefixed.template(`${PREFIX}-VocCoreStack`)).exportNames
      .filter((name) => name.includes(':ExportsOutput'));
    expect(autoExports.length).toBeGreaterThan(0);
    for (const name of autoExports) {
      expect(name.startsWith(`${PREFIX}-VocCoreStack:`)).toBe(true);
    }
  });

  // Unprefixed, one copy's API role could invoke the OTHER copy's ingestors and
  // toggle its schedules — which makes the isolation worthless. The Lambda
  // invoke grants name each function exactly (#234): the enabled plugins'
  // ingestors, the webscraper ingestor and the manual-import processor. The
  // schedule-rule grant keeps its trailing `*` for the `-<account>-<region>`
  // suffix, prefixed so it stays inside this deployment.
  const apiPolicyResources = (): string[] => nameInventory(prefixed.template(`${PREFIX}-VocApiStack`)).policyResources;
  const prefixedArn = (service: string, tail: string): string =>
    `arn:aws:${service}:${SYNTH_REGION}:${SYNTH_ACCOUNT}:${tail}`;

  it('grants invoke and the schedule rules on exact names, with no wildcard', () => {
    const resources = apiPolicyResources();
    expect(resources.filter((resource) => /:function:|:rule\//.test(resource) && resource.includes('*'))).toStrictEqual([]);
    expect(resources).toContain(prefixedArn('lambda', `function:${PREFIX}-voc-manual-import-processor-<AWS::AccountId>-<AWS::Region>`));
  });

  it('grants invoke on exactly the ingestors this deployment creates', () => {
    const functionPrefix = 'AWS::Lambda::Function FunctionName = ';
    const createdIngestors = nameInventory(prefixed.template(`${PREFIX}-VocIngestionStack`)).physicalNames
      .filter((name) => name.startsWith(`${functionPrefix}${PREFIX}-voc-ingestor-`))
      .map((name) => prefixedArn('lambda', `function:${name.slice(functionPrefix.length)}`));
    const grantedIngestors = apiPolicyResources().filter((resource) => resource.includes(`:function:${PREFIX}-voc-ingestor-`));
    expect(createdIngestors.length).toBeGreaterThan(0);
    expect(new Set(grantedIngestors)).toStrictEqual(new Set(createdIngestors));
  });

  it('grants the schedule-rule actions on exactly the rules this deployment creates', () => {
    const rulePrefix = 'AWS::Events::Rule Name = ';
    const createdRules = nameInventory(prefixed.template(`${PREFIX}-VocIngestionStack`)).physicalNames
      .filter((name) => name.startsWith(`${rulePrefix}${PREFIX}-voc-ingest-`) && name.includes('-schedule-'))
      .map((name) => prefixedArn('events', `rule/${name.slice(rulePrefix.length)}`));
    const grantedRules = apiPolicyResources().filter((resource) => resource.includes(`:rule/${PREFIX}-voc-ingest-`));
    expect(createdRules.length).toBeGreaterThan(0);
    expect(new Set(grantedRules)).toStrictEqual(new Set(createdRules));
  });

  it('points no grant at the unprefixed namespace, which is the other deployment', () => {
    const unprefixed = apiPolicyResources().filter((resource) => /:(?:function:|rule\/)voc-/.test(resource));
    expect(unprefixed).toStrictEqual([]);
  });

  it('resolves the manually triggered ingestor name in CDK, not in the handler', () => {
    // POST /sources/{source}/run used to rebuild `voc-ingestor-{source}-{account}-{region}`
    // inside integrations_handler.py. Under a prefix that names a function which
    // does not exist: ResourceNotFoundException, surfacing to the user as "the
    // scraper runs but pulls no reviews". The pattern is per-plugin, so one
    // fixed name will not do — but resolving it is still infrastructure's job.
    const env = nameInventory(prefixed.template(`${PREFIX}-VocApiStack`)).environmentNames;
    expect(env).toContain(
      `INGESTOR_FUNCTION_NAME_PATTERN = ${PREFIX}-voc-ingestor-{source}-<AWS::AccountId>-<AWS::Region>`,
    );
    expect(env).toContain(
      `INGEST_SCHEDULE_RULE_NAME_PATTERN = ${PREFIX}-voc-ingest-{source}-schedule-<AWS::AccountId>-<AWS::Region>`,
    );

    // The pattern must name functions that this deployment actually creates.
    // voc-design-capture lives in this stack too but is not an ingestor (no source, never run by source).
    const ingestors = nameInventory(prefixed.template(`${PREFIX}-VocIngestionStack`)).physicalNames
      .filter((name) => name.includes('AWS::Lambda::Function FunctionName'))
      .filter((name) => !name.includes(`${PREFIX}-${DESIGN_CAPTURE_FUNCTION_BASE_NAME}-`));
    expect(ingestors.length).toBeGreaterThan(0);
    for (const ingestor of ingestors) {
      expect(ingestor).toContain(`${PREFIX}-voc-ingestor-`);
    }
  });

  it('names each schedule rule under the prefix and hands no ingestor a rule name to disable', () => {
    // 8.00.00: the circuit breaker disables no rule (the rule fans the tick out to every workspace), so no ingestor
    // is told a rule's name; the integrations API's PUT /sources/{source}/disable builds it from
    // INGEST_SCHEDULE_RULE_NAME_PATTERN (above). (The unprefixed half, with no DisableRule grant on any ingestor
    // role, is pinned in lib/stacks/ingestion-stack.test.ts.)
    const template = prefixed.template(`${PREFIX}-VocIngestionStack`);
    const ruleNames = nameInventory(template).physicalNames
      .filter((name) => name.startsWith('AWS::Events::Rule Name = '))
      .map((name) => name.slice('AWS::Events::Rule Name = '.length));
    expect(ruleNames.length).toBeGreaterThan(0);
    for (const ruleName of ruleNames) expect(ruleName).toContain(`${PREFIX}-voc-ingest-`);

    expect(nameInventory(template).environmentNames
      .filter((entry) => entry.startsWith('INGEST_SCHEDULE_RULE_NAME = '))).toStrictEqual([]);
  });

  it('hands each ingestor this deployment\'s workspace parameters, and names no other copy\'s', () => {
    // A run in a workspace reads `/<prefix>-voc/ws/{ws}/credentials/{plugin}` (docs/multi-workspace.md, decision 19). Unprefixed, one copy's ingestors would read the other copy's
    // workspaces' credentials.
    const inventory = nameInventory(prefixed.template(`${PREFIX}-VocIngestionStack`));
    const declared = inventory.environmentNames.filter((entry) => entry.startsWith('WORKSPACE_PARAMETER_PREFIX = '));
    expect(new Set(declared)).toStrictEqual(new Set([`WORKSPACE_PARAMETER_PREFIX = /${PREFIX}-voc/ws`]));
    const parameters = inventory.policyResources.filter((resource) => resource.includes(':parameter/'));
    expect(parameters.length).toBeGreaterThan(0);
    const thisCopy = `arn:aws:ssm:${SYNTH_REGION}:${SYNTH_ACCOUNT}:parameter/${PREFIX}-voc/ws/ws_${'?'.repeat(26)}/`;
    expect(parameters.filter((resource) => !resource.startsWith(thisCopy))).toStrictEqual([]);
    expect(inventory.policyResources.filter((resource) => resource.includes(':secretsmanager:') && resource.includes('voc/ws')))
      .toStrictEqual([]);
  });

  it('lets a scheduled ingestor invoke only functions of this deployment: its own (the tick\'s fan-out), the GitHub Apps\' token function and the workspace delete job', () => {
    const inventory = nameInventory(prefixed.template(`${PREFIX}-VocIngestionStack`));
    const functionPrefix = 'AWS::Lambda::Function FunctionName = ';
    const arnOf = (name: string) => `arn:aws:lambda:${SYNTH_REGION}:${SYNTH_ACCOUNT}:function:${name.slice(functionPrefix.length)}`;
    const created = inventory.physicalNames.filter((name) => name.startsWith(`${functionPrefix}${PREFIX}-voc-ingestor-`))
      .map(arnOf);
    const processing = nameInventory(prefixed.template(`${PREFIX}-VocProcessingStack`)).physicalNames;
    const processingFunctions = (base: string) =>
      processing.filter((name) => name.startsWith(`${functionPrefix}${PREFIX}-${base}-`)).map(arnOf);
    // The github_issues ingestor's token function (the engineering agents, on by default), VocProcessingStack's.
    const tokens = processingFunctions('voc-engineering-app-tokens');
    expect(tokens).toHaveLength(1);
    // (8.00.00, G108) The S3-triggered ingestor's hand-over of a late upload to the workspace's delete job (the hard
    // delete, on by default), VocProcessingStack's.
    const deletes = processingFunctions('voc-workspace-delete');
    expect(deletes).toHaveLength(1);
    const invoked = inventory.policyResources.filter((resource) => resource.includes(':function:'));
    expect(invoked.length).toBeGreaterThan(0);
    expect(invoked.filter((resource) => ![...created, ...tokens, ...deletes].includes(resource))).toStrictEqual([]);
  });

  it('synthesizes with zero warnings', () => {
    // A synth that returns has no unacknowledged cdk-nag finding either: cdk-nag 3
    // fails the synth on one (a SynthFailure here). This covers the acknowledgements
    // rendered from prefixed names (the logs-diagnostics and alerting ARNs, the
    // cross-stack exports `<prefix>-VocCoreStack:Exports…`): a hardcoded name there
    // would stop matching under a prefix and leave a fresh IAM5 finding behind.
    //
    // The collector this reads is itself guarded — see
    // lib/test-support/synth-app.test.ts. It has to be: an empty annotation
    // list is indistinguishable from a clean synth, and that is exactly how
    // this assertion previously passed while four IAM5 errors were being
    // emitted.
    expect(prefixed.readsRealAnnotations, 'the annotation collector found nothing at all').toBe(true);
    const found = diagnostics(prefixed);
    expect(found, JSON.stringify(found, null, 2)).toStrictEqual([]);
  });
}, SYNTH_TIMEOUT_MS);

// SYNTH_TIMEOUT_MS, not the global default: this describe synthesizes the app
// inside a test case (the rejection has to observe a synth FAILING, which the
// module-level synths cannot show). Scoped here rather than in vitest.config.ts
// so a hung test in an unrelated suite still fails in five seconds.
describe('the name-length budget', () => {
  it('rejects a prefix that overruns the longest name the app generates', () => {
    // A prefix that silently produces a 70-character rule name is a deploy-time
    // error with a useless message, so it has to fail at synth instead.
    let failure: SynthFailure | undefined;
    try {
      synthApp({ deploymentPrefix: 'staging' });
    } catch (error) {
      if (error instanceof SynthFailure) failure = error;
      else throw error;
    }
    expect(failure, 'expected the 7-character prefix "staging" to be rejected').toBeDefined();

    const message = failure?.output ?? '';
    // Names the offending resource...
    expect(message).toContain('voc-ingest-app_reviews_android-schedule');
    // ...its actual and permitted length...
    expect(message).toContain('over the 64-character limit');
    // ...and the remaining budget, so the operator can pick a prefix that fits.
    expect(message).toContain('Use a prefix of at most 1 character');
  });

  it('accepts the longest prefix that does fit', () => {
    // The complement of the rejection above: the guard must be a real ceiling,
    // not merely conservative. One character is what the app's longest name
    // leaves, and it must synthesize.
    expect(prefixed.stackNames).toHaveLength(5);
  });
}, SYNTH_TIMEOUT_MS);

/**
 * Names scoped to a single RestApi, which is itself per-deployment: an
 * authorizer name only has to be unique inside its own API, so it needs no
 * prefix to keep two deployments apart.
 */
function isApiScopedName(inventoryEntry: string): boolean {
  return inventoryEntry.startsWith('AWS::ApiGateway::Authorizer Name = ');
}

/**
 * The prefixed form of one inventory entry.
 *
 * `Type Property = voc-x-<tokens>` -> `... = <PREFIX>-voc-x-<tokens>`, and for a
 * path-shaped name the prefix lands on the `voc` segment:
 * `/aws/lambda/voc-x` -> `/aws/lambda/<PREFIX>-voc-x`. That placement is not
 * cosmetic — `/aws/...` is a namespace CloudWatch understands, and the api-stack
 * log groups are `/aws/lambda/${uniqueName(base)}`, so front-prefixing would
 * give two shapes for the same kind of resource in one deployment.
 *
 * Written as one regex replace on the first `voc`-stemmed segment rather than DeploymentNaming.prefixed()'s
 * segment walk, so this independent oracle (the test must not import the rule it pins) is a second algorithm,
 * not a copy of the first.
 * A name with no `voc` segment prefixes its last segment, so a path stays a path: unreachable for the
 * names the app generates (every one is `voc`-stemmed); lib/utils/naming.test.ts pins the rule itself.
 *
 * An AgentCore browser's or profile's name (`voc_web_reviews`) allows no `-`: it
 * takes `<PREFIX>_` instead (lib/utils/naming.ts agentCoreName). A gateway's name
 * does take `-`, so it is prefixed like the rest.
 */
function insertPrefix(inventoryEntry: string): string {
  const [head, ...rest] = inventoryEntry.split(' = ');
  const name = rest.join(' = ');
  if (/^[A-Za-z]\w*$/.test(name)) return `${head ?? ''} = ${PREFIX}_${name}`; // an agentCoreName: no `-`, no account or region
  const lastSegment = name.lastIndexOf('/') + 1;
  const prefixed = /(?:^|\/)voc/.test(name)
    ? name.replace(/(^|\/)(?=voc)/, `$1${PREFIX}-`)
    : `${name.slice(0, lastSegment)}${PREFIX}-${name.slice(lastSegment)}`;
  return `${head ?? ''} = ${prefixed}`;
}
