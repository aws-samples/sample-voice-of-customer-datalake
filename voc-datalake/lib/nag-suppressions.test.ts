/**
 * Every cdk-nag finding is acknowledged, and every acknowledgement the app declares still covers a finding.
 *
 * An acknowledgement outlives the resource or the finding it was written for: the resource is removed, a
 * grant is narrowed, a rendered ARN stops matching. It then covers nothing today and, worse, covers the NEXT
 * identical finding on that construct without anyone reviewing it. Nothing else notices: cdk-nag 3 reports
 * findings, never acknowledgements that matched none.
 *
 * How. The real app (`bin/voc-datalake.ts`) is synthesized IN PROCESS with `AwsSolutionsChecks` replaced by a
 * subclass that records every finding cdk-nag computes (its `applyRule`, before the acknowledgement check):
 * the resource and the id (`AwsSolutions-IAM5[<finding>]`, or the bare rule). The acknowledgement covering
 * a finding is found the way cdk-nag looks (lib/utils/nag-ack.ts `acknowledgementCovering`: the resource,
 * then its ancestors), nearest first. A declared acknowledgement that covered nothing in EITHER synth shape
 * is unused:
 *
 *   - the default deploy, and
 *   - every context-gated feature on (inbound email, participant email + the board pool, the fixture
 *     provider, a model pin, Bedrock model access, data protection), so one only a context flag turns on counts.
 *
 * An acknowledgement is identified by its id and reason, not by the construct it sits on: a shared list
 * (`cdkCustomResourceSuppressions` on every provider) is judged across all of them, so it
 * is used when any one placement needs it.
 */
import { mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

import type { CfnResource } from 'aws-cdk-lib';
import type { IApplyRule } from 'cdk-nag';
import type { IConstruct } from 'constructs';
import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest';

import { ALL_FEATURES_CONTEXT } from './test-support/all-features-context';
import { isRecord } from './test-support/guards';
import { SYNTH_ACCOUNT, SYNTH_REGION, SYNTH_TIMEOUT_MS } from './test-support/synth-app';
import { byCodeUnit } from './utils/compare';
import { acknowledgementCovering, acknowledgementsOn, MIN_REASON_LENGTH } from './utils/nag-ack';

const PROJECT_ROOT = join(__dirname, '..');
const PACK = 'AwsSolutions-';

/** One finding cdk-nag computed: the resource and the id an acknowledgement must name. */
interface Finding {
  readonly resource: CfnResource;
  readonly id: string;
}

const recorder = vi.hoisted(() => ({ findings: new Array<Finding>(), roots: new Array<IConstruct>() }));

vi.mock('cdk-nag', async (importOriginal) => {
  const original = await importOriginal<typeof import('cdk-nag')>();
  /** The ids cdk-nag 3.1.0 derives from a rule result (`NagPack.applyRule`), acknowledged or not. */
  const idsOf = (ruleId: string, params: IApplyRule): string[] => {
    try {
      const result = params.rule(params.node);
      if (result === original.NagRuleCompliance.NON_COMPLIANT) return [ruleId];
      return Array.isArray(result) ? result.map((finding) => `${ruleId}[${finding}]`) : [];
    } catch {
      return [ruleId]; // a rule that throws is reported (and acknowledged) by its bare id
    }
  };
  class RecordingChecks extends original.AwsSolutionsChecks {
    override validateScope(scope: IConstruct) {
      recorder.roots.push(scope);
      return super.validateScope(scope);
    }
    protected override applyRule(params: IApplyRule): void {
      const ruleId = `${this.readPackName}-${params.ruleSuffixOverride ?? params.rule.name}`;
      for (const id of idsOf(ruleId, params)) recorder.findings.push({ resource: params.node, id });
      super.applyRule(params);
    }
  }
  return { ...original, AwsSolutionsChecks: RecordingChecks };
});

// ── judging ───────────────────────────────────────────────────────────

const unitKey = (id: string, reason: string) => `${id} :: ${reason.slice(0, 70)}`;

interface Judged {
  /** Every acknowledgement of a pack rule the app declares. */
  readonly declared: Set<string>;
  /** The acknowledgements that covered a finding. */
  readonly used: Set<string>;
  /** Findings no acknowledgement covers (`<path> <id>`). */
  readonly unacknowledged: string[];
  /** Declared acknowledgements whose reason is too short (`<path> <id>`). */
  readonly reasonless: string[];
}

/** The pack-rule acknowledgements recorded on `construct`, as units, plus those whose reason is too short. */
function declaredOn(construct: IConstruct): { units: string[]; reasonless: string[] } {
  const acks = acknowledgementsOn(construct).filter(({ id }) => id.startsWith(PACK));
  return {
    units: acks.map((ack) => unitKey(ack.id, ack.reason)),
    reasonless: acks.filter((ack) => ack.reason.trim().length < MIN_REASON_LENGTH).map((ack) => `${construct.node.path} ${ack.id}`),
  };
}

function judged(): Judged {
  const declared = new Set<string>();
  const reasonless: string[] = [];
  for (const construct of recorder.roots.flatMap((root) => root.node.findAll())) {
    const found = declaredOn(construct);
    found.units.forEach((unit) => declared.add(unit));
    reasonless.push(...found.reasonless);
  }
  const used = new Set<string>();
  const unacknowledged: string[] = [];
  for (const { resource, id } of recorder.findings) {
    const covering = acknowledgementCovering(resource, id);
    if (covering) used.add(unitKey(id, covering.reason));
    else unacknowledged.push(`${resource.node.path} ${id}`);
  }
  return { declared, used, unacknowledged, reasonless };
}

function resetRecorder(): void {
  recorder.findings.length = 0;
  recorder.roots.length = 0;
}

// ── the two synth shapes ──────────────────────────────────────────────

/** cdk.json's context + cdk.context.json, no Docker bundling, no frontend-freshness check (synth-app.ts). */
function committedContext(): Record<string, unknown> {
  const read = (file: string): Record<string, unknown> => {
    const parsed: unknown = JSON.parse(readFileSync(join(PROJECT_ROOT, file), 'utf8'));
    return isRecord(parsed) ? parsed : {};
  };
  const cdkJson = read('cdk.json');
  return {
    ...(isRecord(cdkJson.context) ? cdkJson.context : {}), ...read('cdk.context.json'),
    'aws:cdk:bundling-stacks': [], skipFrontendBuildCheck: true,
  };
}

const outdirs: string[] = [];
afterAll(() => { for (const dir of outdirs) rmSync(dir, { recursive: true, force: true }); });

/** Run bin/voc-datalake.ts in process with `context`; `buildHardDelete`: with `-c workspaceHardDelete=true`
 *  (lib/utils/workspace-hard-delete.ts), so the hard delete's findings are judged too. */
async function synthShape(context: Record<string, unknown>, buildHardDelete = false): Promise<Judged> {
  resetRecorder();
  const outdir = mkdtempSync(join(tmpdir(), 'voc-nag-'));
  outdirs.push(outdir);
  vi.stubEnv('CDK_OUTDIR', outdir);
  vi.stubEnv('CDK_DEFAULT_ACCOUNT', SYNTH_ACCOUNT);
  vi.stubEnv('CDK_DEFAULT_REGION', SYNTH_REGION);
  // Never the CDK CLI's marker: bin/ reads the projects' switch's deployed record from SSM only under it.
  vi.stubEnv('CDK_CLI_VERSION', undefined);
  vi.stubEnv('CDK_CONTEXT_JSON', JSON.stringify({ ...committedContext(), ...context,
    ...(buildHardDelete ? { workspaceHardDelete: true } : {}) }));
  vi.resetModules();
  await import('../bin/voc-datalake');
  // bin/voc-datalake.ts builds and synthesizes the app in a promise chain (its region and record checks first), so the
  // import returns before cdk-nag runs: wait for the pack's validateScope (synchronous once called, so a later tick
  // sees every finding it recorded), or this shape would be judged on nothing and the next on this one's findings.
  await vi.waitFor(() => {
    if (recorder.roots.length === 0) throw new Error('cdk-nag has not validated this shape yet');
  }, { timeout: SYNTH_TIMEOUT_MS, interval: 50 });
  vi.unstubAllEnvs();
  return judged();
}

const unusedOf = ({ declared, used }: Pick<Judged, 'declared' | 'used'>) =>
  [...declared].filter((unit) => !used.has(unit)).sort(byCodeUnit);

/** A one-queue app (no DLQ, so AwsSolutions-SQS3 fires) with the recording pack registered. */
async function queueFixture() {
  resetRecorder();
  const { App, Stack, Validations } = await import('aws-cdk-lib');
  const sqs = await import('aws-cdk-lib/aws-sqs');
  const nag = await import('cdk-nag');
  const app = new App({ outdir: mkdtempSync(join(tmpdir(), 'voc-nag-fx-')) });
  outdirs.push(app.outdir);
  const stack = new Stack(app, 'Fx');
  const queue = new sqs.Queue(stack, 'Queue', { enforceSSL: true });
  Validations.of(app).addPlugins(new nag.AwsSolutionsChecks(app));
  return { app, stack, queue };
}

describe('cdk-nag acknowledgements', () => {
  it('reports a planted acknowledgement that covers nothing, and a shadowed one, but not one that covers', async () => {
    const { app, stack, queue } = await queueFixture();
    const { acknowledgeNag, acknowledgeNagOnResource } = await import('./utils/nag-ack');
    acknowledgeNagOnResource(queue, [
      { id: 'AwsSolutions-SQS3', reason: 'A planted queue with no DLQ, on purpose' },
      { id: 'AwsSolutions-S1', reason: 'A planted rule the queue is never checked for' },
    ]);
    acknowledgeNag(stack, [{ id: 'AwsSolutions-SQS3', reason: 'A planted stack-wide twin the queue one shadows' }]);
    app.synth();
    const result = judged();
    expect(result.unacknowledged).toStrictEqual([]);
    expect(unusedOf(result)).toStrictEqual([
      'AwsSolutions-S1 :: A planted rule the queue is never checked for',
      'AwsSolutions-SQS3 :: A planted stack-wide twin the queue one shadows',
    ]);
  });

  it('reports a finding nothing acknowledges', async () => {
    const { app } = await queueFixture();
    expect(() => app.synth()).toThrow(/AwsSolutions-SQS3/);
    expect(judged().unacknowledged).toStrictEqual(['Fx/Queue/Resource AwsSolutions-SQS3']);
  });

  it('refuses a bare rule id as the acknowledgement of the findings cdk-nag 3.1.0 lets it cover', async () => {
    const { app, stack } = await queueFixture();
    const iam = await import('aws-cdk-lib/aws-iam');
    const { acknowledgeNag } = await import('./utils/nag-ack');
    const role = new iam.Role(stack, 'Role', { assumedBy: new iam.ServicePrincipal('lambda.amazonaws.com') });
    role.addToPolicy(new iam.PolicyStatement({ actions: ['s3:GetObject'], resources: ['*'] }));
    acknowledgeNag(stack, [
      { id: 'AwsSolutions-SQS3', reason: 'A planted queue with no DLQ, on purpose' },
      { id: 'AwsSolutions-IAM5', reason: 'A planted blanket acknowledgement of every IAM5 finding' },
    ]);
    // cdk-nag 3.1.0 takes the bare id for every IAM5 finding, so the synth passes; the gate's judging does not.
    expect(() => app.synth()).not.toThrow();
    const result = judged();
    expect(result.unacknowledged).toStrictEqual(['Fx/Role/DefaultPolicy/Resource AwsSolutions-IAM5[Resource::*]']);
    expect(unusedOf(result)).toStrictEqual(['AwsSolutions-IAM5 :: A planted blanket acknowledgement of every IAM5 finding']);
  });

  it('records exactly the ids cdk-nag itself reports (bare rule and per-finding ids)', async () => {
    // The recorder derives ids the way cdk-nag 3.1.0's applyRule does. If a release derives them differently,
    // a stale acknowledgement could look used; this pins the recorder to cdk-nag's own violation report.
    const { stack } = await queueFixture();
    const iam = await import('aws-cdk-lib/aws-iam');
    const sqs = await import('aws-cdk-lib/aws-sqs');
    const nag = await import('cdk-nag');
    new sqs.Queue(stack, 'Plain');
    const role = new iam.Role(stack, 'Role', { assumedBy: new iam.ServicePrincipal('lambda.amazonaws.com') });
    role.addToPolicy(new iam.PolicyStatement({ actions: ['s3:Get*'], resources: ['*'] }));
    resetRecorder();
    const reported = new nag.AwsSolutionsChecks().validateScope(stack).violations.map((v) => v.ruleName);
    const recorded = [...new Set(recorder.findings.map((finding) => finding.id))];
    expect(reported).toStrictEqual(expect.arrayContaining(['AwsSolutions-SQS3', 'AwsSolutions-IAM5[Resource::*]']));
    expect([...recorded].sort(byCodeUnit)).toStrictEqual([...new Set(reported)].sort(byCodeUnit));
  });

  describe('over the default and the all-features synth', () => {
    let shapes: Judged[] = [];
    beforeAll(async () => {
      shapes = [await synthShape({}), await synthShape(ALL_FEATURES_CONTEXT, true)];
    }, SYNTH_TIMEOUT_MS * 2);

    it('acknowledges every finding, each with a reason', () => {
      expect(shapes.flatMap((shape) => shape.unacknowledged)).toStrictEqual([]);
      expect(shapes.flatMap((shape) => shape.reasonless)).toStrictEqual([]);
    });

    it('declares no acknowledgement that covers nothing in either shape', () => {
      const declared = new Set(shapes.flatMap((shape) => [...shape.declared]));
      const used = new Set(shapes.flatMap((shape) => [...shape.used]));
      // The exact number of acknowledged findings, so a change that adds or removes an acknowledgement says so
      // in its diff (and a recorder that misses some fails). Update it with the acknowledgement.
      // 77: the plugin ingestors' raw writes under ws/{one id}/raw/*.
      // 78: the processor's write-once Silver versions under ws/{one id}/silver/* (its ws/{one id}/raw/* puts share
      // the ingestors' finding).
      // Decision 19 (79): the voc/ws/* credentials secrets' findings (the ingestors', the webhook's, the operator
      // APIs' and the workspaces API's, by stack) are gone, and one comes: the
      // integrations and scrapers APIs' Get and Put of every plugin's credentials parameter of one workspace id,
      // voc/ws/{one id}/credentials/* (both roles: lib/utils/workspace-secrets.ts grantWorkspaceParametersReadWrite).
      // An ingestor's or the webhook's read names its own plugins' parameters, with no wildcard to acknowledge.
      // Also counted: the feedback-form API's write-once copy of a workspace form's submission,
      // ws/{one id}/raw/feedback_form/*, and the GitHub webhook's archive of a workspace's delivery,
      // ws/{one id}/raw/github_issues/*.
      // 80: a workspace's page imports under ws/{one id}/memory-imports/* (the memory API's and the extractor's).
      // 81: a workspace's export, ws/{one id}/exports/* (the export job's writes, the workspaces API's signed read;
      // lib/stacks/api-workspace-export.ts).
      // 82: an export's own work objects, ws/{one id}/exports/*/work/*, which an export that may not go on deletes
      // (lib/stacks/workspace-export-worker.ts).
      // 83: every object of one workspace, ws/{one id}/*, which the export job reads into its zip (7.20.00).
      // 84: main's 7.00.00, the document generator's read of the uploaded company logos,
      // company-context/design/logo_????????????.* (CompanyLogoReadPolicy).
      // 85: a workspace's hard delete deletes its credentials parameters, voc/ws/{one id}/credentials/*
      // (lib/stacks/workspace-delete-worker.ts; its ws/{one id}/* versions share 83's finding).
      // 86-89: the cost rollup's Logs Insights reads (lib/stacks/cost-rollup-worker.ts): DescribeLogGroups on
      // log-group:*, StartQuery on the voc-* Lambda groups and their streams, GetQueryResults and StopQuery on *.
      // 88: main's 7.00.02 (through voc-wiki) names the logo keys exactly, so one acknowledgement goes.
      // voc-autonomous's (merged in 7.35.00, its own count 75 -> 96 from the same base, so 88 + 21 = 109):
      // 81 -> 84: the engineering report builder's workspace reads and report writes, and the agents API's report reads.
      // 84 -> 89: the engineering delivery function's own role (the agents' checkpoints, the MicroVMs and their
      // images: 3), the engineering DLQ, no longer a role queue's redrive target (no role queues), so its SQS3, and the
      // board's read of the knowledge packs' objects (one prefix), its IAM5.
      // 89 -> 90: the engineering runtime's read of the quality gate's records for a run's retrospective (one
      // prefix), its IAM5.
      // 90 -> 92: the engineering broker's reads of the agents' submitted patches and of the gate records (two
      // prefixes), their IAM5.
      // 92 -> 88: the Lambda MicroVM grants are gone (the MicroVMs and their images, on the supervisor's and the
      // delivery's roles); AgentCore's are on this deployment's runtimes only, and none exist in either shape.
      // 88 -> 89: the board's read of the quality gate's records, for a flow's gate step (the GO ledger; one prefix),
      // its IAM5.
      // 89 -> 90: the engineering broker's read of the gate runners' gate records (one prefix: the GO ledger needs
      // the gate runner's GO on the final go's tree), its IAM5.
      // 90 -> 91: 7.00.00's CompanyLogoReadPolicy IAM5 (VocCoreStack; 74 -> 75 on main), merged in 7.01.00.
      // 91 -> 92: the agents API's put and delete of the repository connections' parameters (one path), its IAM5.
      // 92 -> 95: the checkout cache's writer (7.05.00): its writes under engineering/cache/ and its read of the
      // entries' READY markers (two prefixes), and the read of those markers by the supervisor and by the delivery
      // function (a wake's continuation), one acknowledgement for both (engineering-runtime-grants.ts grantCacheReadyReads:
      // the same finding and reason), their IAM5. Its read of the connections' parameters is the broker's own
      // acknowledgement (one helper, the same finding and reason).
      // 95 -> 96: the engineering runtime's create of a run's one reactions schedule (7.10.00, engineering-reactions.ts:
      // one schedule group, names voc-eng-reactions-<run>, create only), its IAM5.
      // 109 -> 111: the product-doc extractor's read and put of one workspace's product documents (7.38.00, 3f:
      // `ws/{one id}/projects/*/product_docs/raw/*` and `…/extracted/*`), two findings of its one acknowledgement.
      // 111 -> 114: voc-retention's read of one workspace's text product documents (7.43.00, 3g-b:
      // `ws/{one id}/projects/*/product_docs/raw/*.md`, `…/raw/*.txt` and `…/extracted/*`), three findings of its one
      // acknowledgement.
      // 114 -> 116 (7.45.00): the GitHub Apps' token function's read of the Apps' keys (engineering-app-tokens.ts:
      // `…/_github-app/*/key`) and the webhook role's read of their webhook secrets (`…/_github-app/*/webhook`), one
      // finding each, their IAM5.
      // 116 -> 117 (7.48.00, 3g-d): voc-retention's read of the deployment's product documents' extracted text
      // (`projects/*/product_docs/extracted/*`), one finding of the same acknowledgement.
      // 117 -> 122 (7.50.00): the IAM5 findings of the 7.50.00 grants, each acknowledged where it is made: the
      // runtime's read of the understanders' triage records (`…/_triage/*`), Learn's read of the agents' transcripts
      // (`…/_transcripts/*`), the run's end's create-only writes of its manifest (`ws/default/runs/*/_manifest/*`) and
      // of the transcripts' index (`ws/default/transcripts-index/*`), and the readiness checks' reads.
      // 122 -> 127 (7.51.00): the board's read of a done step's recorded outputs for its assertions (the agents'
      // findings and notes, their submitted patches, a triage: three findings of its one acknowledgement), and the
      // runtime's read of a parent run's patches and create-only writes of a child run's seeds (two findings).
      // 127 -> 131 (7.51.00): the Agents API's reads of the runs' transcripts, patches, gate records and manifests
      // for the run workspace (api-engineering-run-reads.ts: four findings of its one acknowledgement).
      // 131 -> 134 (7.52.00): the knowledge flows' reads, each acknowledged where it is made: the agents API's and the
      // broker's of the knowledge packs' objects (`ws/default/knowledge/*`: an approval's rendering, the preview, the
      // docs the broker renders again) and the runtime's of the understanders' tenets records (`…/_tenets/*`).
      // 134 -> 135 (7.52.00): the board's read of a Tenets run's draft for its tenets.recorded assertion (one more
      // finding of its recorded outputs' acknowledgement, engineering-bus.ts).
      // 135 -> 137 (7.53.00): the scheduled cross-run Learn pass's records, `ws/default/learn/*`: the runtime's
      // create-only put (engineering-cross-run.ts) and the Agents API's read (api-engineering-run-reads.ts, a fifth
      // finding of its one acknowledgement); the pass's read of the manifests shares the run's end's finding.
      // 137 -> 138 (7.53.00, counted on the integrated batch): the runtime's read of the Kiro harness's saved sessions
      // (`…/_kiro/*`), which a child run's seed copies: one more finding of the patches' and sessions' acknowledgement.
      // 138 -> 139 (7.54.00): the board's read of the reviewers' verdicts (`…/_review/*`) for review.no_blocking: one
      // more finding of its recorded outputs' acknowledgement (engineering-bus.ts).
      // (7.57.00's GitHub App user authorizations' path, six findings, is gone with the app's own open of the upstream
      // pull request: 7.58.00, back to 139.)
      // 139 -> 141 (7.60.00): the fine-grained connections' write tokens' path (`/[<prefix>-]voc/engineering-token/*`):
      // the broker's read (engineering-broker.ts grantWriteTokenReads) and a second finding of the Agents API's put
      // and delete acknowledgement (api-assistant-lambdas.ts grantConnectionCredentialWrites).
      // 141 -> 145 (7.62.00): the Documents Library's objects: the projects API's `library/*` and `ws/{one id}/library/*`
      // (its workspace-objects statement) and voc-retention's reads of their extracted text (`library/*\/extracted`,
      // `ws/{one id}/library/*\/extracted`), each its own finding of an existing acknowledgement.
      // 145 -> 150 (7.69.00, the all-features shape's -c voicePersonas=true): the projects API's voice sessions'
      // `scratch/voice/*` (its workspace-objects statement, a finding of the raw prefixes' acknowledgement), and the
      // relay's role (voice-relay.ts): a session's evidence and transcript parts and its runtime's log groups and streams.
      // 150 -> 151 (7.67.00, counted on the wave's integrated stack): the manual-import API's write-once archives of an
      // import in a workspace, `ws/{one id}/raw/*` (ManualImportLambdaRole), a finding of VocApiStack's objects'
      // acknowledgement. 7.70.00's grants add none.
      // 151 -> 150 (7.71.00, review round 1, F1): the count above held 7.71.00's own trial schedules' AwsSolutions-IAM5
      // on WorkspacesLambdaRole (`scheduler:CreateSchedule` on the trials group's `voc-trial-*` names), gone with the
      // per-trial schedules: the expiry's hourly rule reads the ends from the listing.
      // 150 -> 151 (the all-features shape's -c workspaceHardDelete=true): voc-workspace-delete's version deletes and
      // upload aborts under the S3 import bucket's `ws/{one id}/*` (the `importObjects` grant), acknowledged on its role.
      // 7.93.00 (3g-d2) adds none: the review registries marker seed's log group is named `/aws/lambda/<function>`,
      // inside the logs API's existing pattern, so no new log-group wildcard is granted.
      // 151 -> 150 (7.104.00): the document generator reads its project's whole `projects/*/product_docs/*` (the
      // product extract sends an uploaded image itself), a finding of the raw prefixes' existing acknowledgement; its
      // own `…/product_docs/extracted/*` one, which nothing else in VocApiStack used, is gone.
      // 150 -> 152 (7.104.00, review round 1, S6): the generator's read narrowed to `…/product_docs/extracted/*` and
      // `…/product_docs/raw/*` (one statement, GetObject only, never `source/`), each a finding of the raw prefixes'
      // acknowledgement.
      // 152 -> 153 (7.106.00, 3h-S3b): the projects API's read, write and version delete of one workspace id's
      // `ws/{one id}/projects/*/product_docs/*` (its projects' product documents), a finding of VocApiStack's objects'
      // acknowledgement.
      // 153 -> 155 (7.114.00, KB-1): an Understand run's end reads the mappers' notes
      // (`ws/default/runs/*/*/commits/*/*/attempt-*/*.jsonl`) and reads and writes a pack version's objects
      // (`ws/default/knowledge/*/*/v*/*`), two findings of the runtime role's pack drafts acknowledgement.
      // 155 -> 156 (7.291.00, Node 24 pinned): AwsSolutions-L1 (the latest runtime) on the three Node Lambdas, the chat
      // stream, the plan step and the CDN signing keys (nag-suppressions.ts nodeRuntimePinSuppressions), which run the
      // pinned nodejs24.x, one acknowledgement for the three.
      // 156 -> 157 (3h-S6): the read, write and version delete of one workspace id's `ws/{one id}/avatars/*` (its
      // persona avatars) by the projects API and the persona generator, and the importer's read and write, a finding of
      // VocApiStack's objects' acknowledgement.
      // 157 -> 158 (7.313.00, company context per workspace, part 2a): the settings role's read and put of a workspace's design
      // objects (`ws/{one id}/company-context/design/*`), one finding of the API stack's object acknowledgement.
      // 158 -> 160 (7.320.00, part 2b): the settings role's version delete of a workspace's reference copies
      // (`ws/{one id}/company-context/design/logo_preview_*` and `icons_*`), two findings of the same acknowledgement.
      // 160 -> 161 (E2, 7.331.00): the email inbox's write-once Put of a workspace's raw copy of its email,
      // `ws/{one id}/raw/email_intake/*`, a finding of VocIngestionStack's objects' acknowledgement.
      // 161 -> 162 (7.355.00, 3h-S7): the projects API's read, write and version delete of one workspace id's
      // `ws/{one id}/prototypes/*` (its prototypes), a finding of VocApiStack's objects' acknowledgement.
      // 162 -> 161 (7.407.00, Node 26 pinned): nodejs26.x is the latest runtime Lambda offers, so AwsSolutions-L1 no
      // longer fires on the three Node Lambdas and 7.291.00's nodeRuntimePinSuppressions is gone; if the pin ever falls
      // behind the newest runtime again, that finding comes back and is acknowledged again.
      // 161 -> 162 (7.494.00, B2b-3): the engagement API's write-once Put of a workspace's board raw copies,
      // `ws/{one id}/raw/feature_requests/*`, a finding of VocApiStack's objects' acknowledgement.
      // 162 -> 164 (7.582.00): voc-retention's version deletes of a reached engineering run's objects, `ws/default/runs/*`
      // and `ws/default/reports/*` in voc-eng-workspace (retention-engineering-objects.ts), each a finding of its own.
      // 164 -> 167 (the owner's "Fix it first", 12-13, the all-features shape's -c voicePersonas=true): a workspace's
      // voice scratch, `ws/{one id}/scratch/voice/*`: the projects API's read, write and version delete (a finding of
      // VocApiStack's objects' acknowledgement) and the relay's evidence read and transcript writes (two findings of
      // its role's own acknowledgement, voice-relay.ts).
      // 167 -> 171 (the owner's "Fix it first", 12-13, the all-features shape's -c voicePersonas=true): voc-retention's
      // reach into the voice scratch (retention-voice-scratch.ts): its deletes of `scratch/voice/*` and
      // `ws/{one id}/scratch/voice/*` (the role's) and its reads of their `*/evidence.json` (the listings policy's).
      // 171 -> 172 (7.604.00, the owner's (d) (3)): voc-idempotency's DDB3, point-in-time recovery off on a one-hour
      // cache never restored (lib/stacks/core-stack.ts).
      // 172 -> 173 (7.608.00, the plan check step): the engineering runtime's tick role reads the plan reviewers'
      // reviews, `ws/*/runs/*/plan-reviewer-*/commits/*/_review/attempt-*/review.json`, read only
      // (engineering-runtime-grants.ts grantPlanReviewReads, its IAM5).
      // 173 -> 174 (7.614.00): the Bedrock data retention resource's handler, `Resource::*` for the account-level
      // retention pair, the agreement actions and the Marketplace pair, its one role (engineering-fable-retention.ts).
      // 174 -> 175 (7.617.00): the Fable price resource's handler, `Resource::*` for pricing:GetProducts (no
      // resource-level permission), its one role (engineering-fable-price.ts).
      // 175 -> 176 (8.00.00, api-core-policies.ts): the workspaces API's signing of a workspace's export, `ws/{one
      // id}/exports/*`, now in its policy in VocCoreStack, acknowledged there as VocCoreStack's own bucket; the same
      // finding from VocApiStack read as VocProcessingStack's (one import of the same export), so it counted once.
      // 176 -> 209 (8.00.00, every workspace's engineering agents, core-buckets.ts engineeringGrantScopesOf): each
      // engineering object grant that named `ws/default/…` names `ws/ws_<26 ?>/…` beside it, one more finding of the
      // same acknowledgement each (the run reads, reports, knowledge packs, readiness probe, bus, broker, runtime,
      // cross-run Learn), and the workspace export's and delete's engineering objects in the default shape.
      // 209 -> 211 (8.00.00 per workspace, migration-default.ts erasureScopesOf): voc-retention's deletion of a reached
      // engineering run's objects names `ws/ws_<26 ?>/runs/*` and `…/reports/*` beside `default`'s (every
      // workspace's engineering data is the erasure's), two more findings of its acknowledgement
      // (retention-engineering-objects.ts).
      // 211 -> 213 (8.00.00 per workspace, the engineering credentials per scope, engineering-app-tokens.ts): the GitHub
      // Apps' key and webhook-secret reads also name a workspace's own `…/engineering/ws/ws_<26 ?>/_github-app/*/…`
      // parameters beside the deployment's, two more findings of their acknowledgements.
      // 213 -> 214 (8.00.00 per workspace, W7d, workspace-delete-parameters.ts): the hard delete's parameter deletes
      // are each workspace's own segments, `…/engineering/ws/ws_<26 ?>/*`, `…/engineering-token/ws/ws_<26 ?>/*` and
      // `…/engineering-kiro/ws/ws_<26 ?>/*` (whatever the harness), in place of the two paths whole (now only with
      // -c engineeringWorkspace) and a workspace's Kiro key's one name, three findings for two.
      // 214 -> 215 (8.00.00 per workspace, X5 G2): the document generator's read of a workspace's image upload,
      // `ws/{one id}/projects/*/product_docs/raw/*` (api-job-lambdas.ts WORKSPACE_PRODUCT_SOURCE_IMAGE_READ), a finding
      // of VocApiStack's objects' acknowledgement.
      // 214 -> 212 (8.00.00 per workspace, G27, the all-features shape's voice personas): the relay's role reads no
      // evidence (voice-relay.ts: the presigned GET its session row holds), so its two findings of
      // `scratch/voice/*/evidence.json` and `ws/{one id}/scratch/voice/*/evidence.json` are gone.
      // 214 -> 220 (8.00.00, G210, the quarantine: lambda/shared/quarantine.py): the plugin ingestors' write-once Puts
      // of `quarantine/*` and `ws/{one id}/quarantine/*` (two findings of VocIngestionStack's objects' acknowledgement),
      // and voc-retention's deletes of both (the role's) and its reads there (the listings policy's), four findings
      // (retention-quarantine.ts).
      // Together 214 + 1 - 2 + 6 = 219 (the two groups' merge), then 227 once every 8.00.00 group was merged (A, B, C,
      // D: counted on the merged synth at test time, the streams' own counts above being per branch); each one's
      // reason is held to MIN_REASON_LENGTH by acknowledgeNag and by the reasonless check above.
      // 227 -> 239 (8.00.00, the K wave merged): voc-retention's rewrite of a whole-file original it reaches (G90,
      // retention-whole-files.ts: the five whole-file folders of raw/ and four of one workspace id's, nine findings),
      // its version deletes of an email original (retention-email-copies.ts, the inbox's inbound-raw/*), its own
      // failure queue's SQS3 (G101/G119, retention-invoke.ts), and the logs API's queue-peek kms:Decrypt, in its
      // VocCoreStack policy since 8.00.00 (api-logs-diagnostics.ts), acknowledged there.
      // 239 -> 240 (8.00.00, G91, the owner's answer of 2026-12-28): the rewrite role of a workspace's S3 import
      // originals, its reads, puts and version deletes of one workspace id's `ws/{id}/raw/s3_import/*`
      // (retention-import-rewrite.ts), one finding.
      expect({ declared: declared.size, used: used.size }).toStrictEqual({ declared: 240, used: 240 });
      expect(unusedOf({ declared, used })).toStrictEqual([]);
    });
  });
});
