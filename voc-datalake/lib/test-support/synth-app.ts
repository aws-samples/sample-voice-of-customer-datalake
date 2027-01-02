/**
 * Test support: synthesize the WHOLE app (bin/voc-datalake.ts) out of process.
 *
 * The prefix tests have to exercise the real entrypoint, not a hand-assembled
 * stack graph: stack ids, cross-stack export names and the `deploymentPrefix`
 * context read all live in `bin/`, and a test that reconstructs them would
 * verify its own copy rather than what `cdk synth` produces.
 *
 * Not a `*.test.ts` file, so vitest's `include` never picks it up as a suite.
 */
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync, readdirSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

import * as cxapi from 'aws-cdk-lib/cx-api';
import { z } from 'zod';

import { isRecord } from './guards';
import type { NameInventory } from './name-inventory';
import { sharedSynth } from './synth-cache';
import { byCodeUnit } from '../utils/compare';
import { WORKSPACE_HARD_DELETE_CONTEXT } from '../utils/workspace-hard-delete';

/** The fake read's answer (fake-deployed-record-read.ts parses it), the shape of lib/utils/workspaces-native.ts
 *  `DeployedRead`, written out here so this file imports nothing the read adds (it loads on code without it). */
type FakeAnswer =
  | { readonly kind: 'value'; readonly value: string; readonly account: FakeAccount }
  | { readonly kind: 'not-found'; readonly account: FakeAccount }
  | { readonly kind: 'no-credentials' }
  | { readonly kind: 'failed'; readonly error: string; readonly cause: 'denied' | 'credentials' | 'other' };
type FakeAccount = 'deployment' | 'other' | 'unbootstrapped' | 'unreadable';
/** The fake stack read's answer, the shape of lib/utils/workspaces-native-detect.ts `StackRead`. */
type FakeStackAnswer =
  | { readonly kind: 'found'; readonly status: string; readonly account: 'deployment' | 'other' }
  | { readonly kind: 'not-found' }
  | Extract<FakeAnswer, { kind: 'no-credentials' | 'failed' }>;

/** The fake: `answer` for a read of `parameterName`, the deployment's own "not found" for any other name; `stack`
 *  for the read of VocCoreStack (8.00.00's detection), by default found `UPDATE_COMPLETE` in the deployment's account
 *  (an existing deployment). */
export interface FakeDeployedRead {
  readonly parameterName: string;
  readonly answer: FakeAnswer;
  readonly stack?: FakeStackAnswer;
}

/** Where the fake's answer travels to the preload (fake-deployed-record-read.ts reads the same name). */
const FAKE_DEPLOYED_READ_ENV = 'VOC_FAKE_DEPLOYED_READ';
/** The AWS credential variables a fake synth runs without. */
const AWS_CREDENTIAL_ENV = ['AWS_PROFILE', 'AWS_DEFAULT_PROFILE', 'AWS_ACCESS_KEY_ID', 'AWS_SECRET_ACCESS_KEY',
  'AWS_SESSION_TOKEN'];
/** What the CDK CLI sets in the app's environment; bin/ reads SSM only under it. */
const { CLI_VERSION_ENV } = cxapi;
/** The preload that answers the deployed record's read with the fake (`SynthOptions.deployedRead`). */
const FAKE_DEPLOYED_READ_PRELOAD = join(__dirname, 'fake-deployed-record-read.ts');

const PROJECT_ROOT = join(__dirname, '..', '..');

/** Fixed synth environment, so a template hash depends only on the source. */
export const SYNTH_ACCOUNT = '111111111111';
export const SYNTH_REGION = 'us-east-1';

/** Committed fingerprint of the no-prefix synth, relative to the project root. */
export const BASELINE_PATH = 'lib/test-support/baseline.json';

/**
 * Timeout for a suite that calls {@link synthApp} inside a test case.
 *
 * A whole-app synth is ~10s, well past vitest's 5s default. Applied per-suite
 * (`describe(…, SYNTH_TIMEOUT_MS)`) rather than as a global `testTimeout`, so a
 * hung test in one of the other suites still reports in five seconds.
 */
export const SYNTH_TIMEOUT_MS = 120_000;

/** Shape of {@link BASELINE_PATH}. Written by scripts/generate-baseline.ts. */
export interface Baseline {
  description: string;
  stacks: Record<string, { templateSha256: string; names: NameInventory }>;
}

/**
 * The `context` block cdk.json commits.
 *
 * Two subjects, two behaviours, and they are easy to conflate: `{}` is returned
 * when the `context` KEY is absent or is not an object, but an error PROPAGATES
 * when cdk.json ITSELF cannot be read or parsed — a missing file throws `ENOENT`
 * and unparseable JSON throws `SyntaxError`.
 *
 * Throwing there is deliberate, so do not wrap this in a try/catch. A silent `{}`
 * would send every dependent synth back to the bare-`App` context shape, which is
 * exactly the state the S3 log-delivery and IAM statement-count assertions in
 * lib/stacks/core-stack.test.ts exist to rule out: both would then describe a
 * template no deploy of this project produces, and both would still pass.
 */
function cdkJsonContext(): Record<string, unknown> {
  const cdkJson: unknown = JSON.parse(readFileSync(join(PROJECT_ROOT, 'cdk.json'), 'utf8'));
  return isRecord(cdkJson) && isRecord(cdkJson.context) ? cdkJson.context : {};
}

/**
 * The same block, read strictly, for the two suites that use it as an ORACLE.
 *
 * A second body rather than a delegation to {@link cdkJsonContext}, and the
 * independence is load-bearing: both callers compare a value
 * {@link committedFeatureFlags} derives FROM `cdkJsonContext()` against this read,
 * so `return cdkJsonContext()` here would reduce them to `f(x) === f(x)`.
 * Exported so there is one such body rather than the byte-identical copy each
 * suite used to hold — which is also what makes the merge tempting now that both
 * live in this file.
 *
 * That merge passed the ENTIRE suite when measured, and typechecks and lints clean.
 * Hence `cdkJsonContextStrict` in synth-app.test.ts, which is what now catches it.
 * Strict at all because an oracle that degrades to `{}` satisfies its own
 * comparison.
 *
 * @param cdkJsonPath file to read, defaulting to the project's cdk.json.
 *                    Injectable for the same reason {@link committedFeatureFlags}
 *                    takes its context, and it is the seam that makes the merge
 *                    detectable: a delegating body ignores this argument, so any
 *                    fixture whose `context` differs from the committed one
 *                    diverges. No production caller passes it.
 */
export function cdkJsonContextStrict(
  cdkJsonPath: string = join(PROJECT_ROOT, 'cdk.json'),
): Record<string, unknown> {
  return z
    .object({ context: z.record(z.string(), z.unknown()) })
    .parse(JSON.parse(readFileSync(cdkJsonPath, 'utf8')))
    .context;
}

/**
 * Only the CDK FEATURE FLAGS cdk.json commits — no project-level context.
 *
 * Read rather than listed because several flags change the SHAPE of a
 * synthesized template and not merely its details: `@aws-cdk/aws-iam:minimizePolicies`
 * merges IAM statements, and `@aws-cdk/aws-s3:serverAccessLogsUseBucketPolicy`
 * decides whether S3 log delivery is granted by a statement on the destination's
 * bucket policy or by a `LogDeliveryWrite` ACL. A synth that omits them asserts
 * against a template no deploy of this project produces, and a synth that
 * hard-codes a copy of them drifts from cdk.json with nothing failing.
 *
 * Exported for lib/stacks/core-stack.test.ts, which wants exactly this and
 * deliberately NOT the project context {@link baseContext} adds: that suite has
 * cases asserting CDK's own DEFAULTS — `sets case-insensitive sign-in by default
 * (greenfield)` relies on `omitUserPoolUsernameConfiguration` being unset — and a
 * project `-c` default reaching them would silently invert what they measure.
 *
 * The `@aws-cdk` prefix is a deliberate HEURISTIC for "is a feature flag", NOT a
 * structural guarantee. It is a no-op on cdk.json as committed today — every key
 * there is `@aws-cdk`-prefixed — and a barrier against a project key added later.
 * That no-op is a MEASUREMENT, not something a test holds: the assertion in
 * `spreads CDK feature flags only…` is a conjunction, failing only once cdk.json
 * holds an unprefixed key AND this filter has stopped dropping it, so a project
 * key committed on its own leaves that suite green. Its own comment says so.
 *
 * Two known edges below, both recorded because a reader who takes the rule as
 * exact draws the wrong conclusion at either one. No count appears in them on
 * purpose: `aws-cdk-lib` is a caret range, so any figure would go stale on an
 * `npm update` with no committed file changing. Each claim is instead either
 * pointed at the assertion that pins it or dated as a measurement.
 *
 * 1. Exactly one flag in `cx-api`'s `FLAGS` registry, `aws-cdk:enableDiffNoFail`,
 *    is not `@aws-cdk`-prefixed. Were cdk.json to commit it, this filter would
 *    drop it as project context while {@link baseContext} kept it, so the two
 *    would synthesize from different flag sets. Inert: the flag only selects
 *    `cdk diff`'s exit code and cannot alter a synthesized template, so no
 *    assertion in lib/stacks/core-stack.test.ts moves. The "exactly one" is
 *    ASSERTED — `would drop aws-cdk:enableDiffNoFail…` in synth-app.test.ts — so a
 *    CDK upgrade that adds a second unprefixed flag fails there rather than
 *    leaving this paragraph quietly wrong.
 * 2. Filtering by `key in cx.FLAGS` instead is not a fix, because the registry is
 *    not a superset of what a project may commit:
 *    `@aws-cdk/aws-iam:standardizedServicePrincipals` IS committed here but has
 *    expired out of `FLAGS`, so a registry predicate would drop it. Also asserted,
 *    by `cannot use cx-api FLAGS as the predicate instead…`. Inert too — the flag
 *    has no runtime effect in aws-cdk-lib 2.261.0 (zero references in any `.js`
 *    under the package, only a doc comment in aws-iam/lib/principals.d.ts; CDK v2
 *    applies the standardized behaviour unconditionally), and dropping it left
 *    VocCoreStack's template byte-identical. That last one is a MEASUREMENT taken
 *    at 2.261.0, not an assertion: pinning the template here would duplicate what
 *    baseline.json's hash already guards, and would move on the next unrelated
 *    change to this stack.
 *
 * So BOTH edges are inert, for different reasons, and neither predicate is exact.
 * The prefix rule is preferred because it errs toward passing keys THROUGH — not
 * because a registry predicate would break a real deploy.
 *
 * @param context context to filter, defaulting to cdk.json's. Injectable so the
 *                filter itself is directly testable — with cdk.json holding no
 *                project key, deleting the filter changes nothing observable, so
 *                a test that reads only the real file cannot detect its removal.
 *                See `committedFeatureFlags` in synth-app.test.ts.
 */
export function committedFeatureFlags(
  context: Record<string, unknown> = cdkJsonContext(),
): Record<string, unknown> {
  return Object.fromEntries(
    Object.entries(context).filter(([key]) => key.startsWith('@aws-cdk')),
  );
}

/**
 * Context every synth here uses. Mirrors cdk.json + cdk.context.json (the
 * committed project defaults, i.e. what a real deploy gets) plus the two
 * escape hatches template assertions always want: no Docker bundling and no
 * frontend-freshness check.
 *
 * Unfiltered on purpose, unlike {@link committedFeatureFlags}: this one models a
 * real deploy of the whole app, so a project key committed to either file has to
 * reach it.
 */
function baseContext(): Record<string, unknown> {
  const committed: unknown = JSON.parse(readFileSync(join(PROJECT_ROOT, 'cdk.context.json'), 'utf8'));
  // Never the projects' switch (3h-S12a-2a) nor the engineering agents' scope (3g3-c): their records are an operator's
  // local edit, and a fixture synth sets them with `-c` itself when it wants them (lib/utils/workspaces-native.ts,
  // engineering-workspace.ts).
  const local = ['workspacesNative', 'engineeringWorkspace'];
  const projectContext = isRecord(committed)
    ? Object.fromEntries(Object.entries(committed).filter(([key]) => !local.includes(key)))
    : {};
  return {
    ...cdkJsonContext(),
    ...projectContext,
    'aws:cdk:bundling-stacks': [],
    skipFrontendBuildCheck: true,
  };
}

export interface SynthResult {
  /** Absolute path to the cloud assembly directory. */
  outdir: string;
  /** Stack artifact ids present in the assembly, sorted. */
  stackNames: string[];
  /** Parsed template for one stack, by artifact id. */
  template(stackName: string): Record<string, unknown>;
  /**
   * Template text with every 64-hex asset hash replaced by `<ASSET_HASH>`, and
   * the code-hash suffix of a Lambda version's logical id by `<CODE_HASH>`.
   *
   * Asset hashes are digests of the Lambda SOURCE TREE, so they move whenever
   * any Python or frontend file changes — including changes that cannot affect
   * naming. Normalizing them keeps the byte-identity guard pointed at the
   * template structure it is actually asserting about.
   */
  canonicalTemplate(stackName: string): string;
  /**
   * Every diagnostic CDK reported: warnings, errors and info. (cdk-nag 3 findings are not annotations: an
   * unacknowledged one fails the synth, so it surfaces as a {@link SynthFailure} instead.)
   *
   * Read from the per-stack `<stack>.metadata.json` files, NOT from
   * `manifest.json`'s `artifacts[*].metadata`. Cloud assembly manifest v54
   * moved stack metadata out of the manifest into those side files, leaving the
   * manifest key absent — which silently emptied this list and made every
   * "synthesizes with zero warnings" assertion vacuous. `readsRealAnnotations`
   * below keeps that from recurring undetected.
   */
  annotations: SynthAnnotation[];
  /**
   * Whether the collector found ANY annotation at all, of any type.
   *
   * A synth always emits `aws:cdk:logicalId` and `aws:cdk:creationStack`
   * entries, so `false` here means the collector is reading the wrong place
   * again rather than that the app is clean. Asserted by
   * lib/test-support/synth-app.test.ts, so a zero-warnings check can never pass
   * merely because nothing was parsed.
   */
  readsRealAnnotations: boolean;
}

/** One CDK annotation, located by the construct path that raised it. */
export interface SynthAnnotation {
  /** Stack artifact id the annotation belongs to. */
  stack: string;
  /** Construct path that raised it, e.g. `/VocApiStack/Role/DefaultPolicy/Resource`. */
  path: string;
  /** `aws:cdk:warning`, `aws:cdk:error`, `aws:cdk:info`, `aws:cdk:logicalId`, … */
  type: string;
  /** The message, or a JSON rendering of a non-string payload. */
  data: string;
}

/**
 * Annotation types a clean synth must not produce.
 *
 * `aws:cdk:info` is deliberately NOT one of them. bin/voc-datalake.ts raises an
 * info annotation ON PURPOSE whenever the app region is not us-east-1 (the
 * issue #205 web-search bootstrap hint), so including it here would assert
 * something stricter than both the repo convention this encodes — "a clean
 * `cdk synth` prints zero warnings" — and than the app can satisfy: the moment
 * the synth region moved off the pinned us-east-1, or anyone reused this
 * constant for a parameterised region, both zero-warnings guards would go red
 * for correct behaviour. Info annotations are still COLLECTED into
 * {@link SynthResult.annotations}; a suite that wants to assert about one can
 * do so explicitly.
 */
export const DIAGNOSTIC_ANNOTATION_TYPES = ['aws:cdk:warning', 'aws:cdk:error'] as const;

/** The diagnostics (warnings and errors) among `annotations`. */
export function diagnostics(result: Pick<SynthResult, 'annotations'>): SynthAnnotation[] {
  const types: readonly string[] = DIAGNOSTIC_ANNOTATION_TYPES;
  return result.annotations.filter((annotation) => types.includes(annotation.type));
}

/** Thrown when `bin/voc-datalake.ts` exits non-zero (a synth-time guard firing). */
export class SynthFailure extends Error {
  constructor(readonly output: string) {
    super(`app synth failed:\n${output}`);
    this.name = 'SynthFailure';
  }
}

/** Assembly directories created by this process, removed when it exits. */
const assemblyDirs: string[] = [];
let exitHookInstalled = false;

/**
 * A temporary cloud assembly directory, removed by {@link cleanupAssemblyDirs}.
 *
 * A whole-app assembly is ~26 MB — it stages the frontend `dist` and every
 * Lambda asset — and a full `vitest run` makes several, so without cleanup one
 * run leaves hundreds of megabytes behind and `vitest --watch` accumulates
 * without bound. Deletion cannot happen per-call: {@link SynthResult} reads
 * templates lazily from `outdir`, so the directory has to outlive the synth —
 * just not the run.
 *
 * Every suite that synthesizes therefore calls `afterAll(cleanupAssemblyDirs)`.
 * The `process.on('exit')` hook below is NOT a substitute for that, and measuring
 * it is the only reason this comment can say so: vitest terminates its worker
 * processes rather than letting them exit, so the hook never runs there (22
 * assemblies survived a run that had it). It earns its place for the non-vitest
 * callers — scripts/generate-baseline.ts is a plain `ts-node` process.
 */
export function createAssemblyDir(prefix: string): string {
  if (!exitHookInstalled) {
    exitHookInstalled = true;
    process.on('exit', cleanupAssemblyDirs);
  }
  const dir = mkdtempSync(join(tmpdir(), prefix));
  assemblyDirs.push(dir);
  return dir;
}

/** Remove every directory {@link createAssemblyDir} handed out. Idempotent. */
export function cleanupAssemblyDirs(): void {
  while (assemblyDirs.length > 0) {
    const dir = assemblyDirs.pop();
    if (dir) rmSync(dir, { recursive: true, force: true });
  }
}

/** How {@link synthApp} builds the app beyond its context (the test harness's own options; bin/ takes none). */
export interface SynthOptions {
  readonly buildWorkspaceHardDelete?: boolean;
  /** Synthesize as the CDK CLI would (`CDK_CLI_VERSION` set), the deployed record's read answered by this fake
   *  (fake-deployed-record-read.ts, preloaded): `answer` for `parameterName`, not found for any other. Without it the
   *  synth runs outside the CLI, so bin/ reads nothing and no test calls AWS. */
  readonly deployedRead?: FakeDeployedRead;
}

/** The suites that pin the hard delete's job and grants: the app with `-c workspaceHardDelete=true`
 *  (lib/utils/workspace-hard-delete.ts). */
export const HARD_DELETE_BUILD: SynthOptions = { buildWorkspaceHardDelete: true };

/**
 * Synthesize the app with the given extra context. Throws {@link SynthFailure}.
 *
 * Within one vitest run, a synth without a fake read is made once and shared by every file that asks for the same
 * context and region (synth-cache.ts); its assembly then lives in the run's cache, not in {@link createAssemblyDir}.
 *
 * @param region the app's region. Defaults to {@link SYNTH_REGION}, which the
 *               baseline is fingerprinted in; pass another only to observe what
 *               does and does not follow the app out of us-east-1.
 * @param options `buildWorkspaceHardDelete`: synthesize with `workspaceHardDelete` set (the hard delete built), for
 *               the suites that pin its job and grants (lib/utils/workspace-hard-delete.ts).
 */
export function synthApp(context: Record<string, unknown> = {}, region: string = SYNTH_REGION,
  options: SynthOptions = {}): SynthResult {
  const synthContext = options.buildWorkspaceHardDelete ? { ...context, [WORKSPACE_HARD_DELETE_CONTEXT]: true } : context;
  const fullContext = { ...baseContext(), ...synthContext };
  // A synth with a fake read is never shared (synth-cache.ts): those suites watch their own output directory.
  const shared = options.deployedRead === undefined
    ? sharedSynth('app', { context: fullContext, region }, (dir) => { runSynth(dir, fullContext, region, options); })
    : undefined;
  if (shared !== undefined) return readAssembly(shared);
  const outdir = createAssemblyDir('voc-synth-');
  runSynth(outdir, fullContext, region, options);
  return readAssembly(outdir);
}

/** Run bin/voc-datalake.ts out of process into `outdir`. Throws {@link SynthFailure}. */
function runSynth(outdir: string, fullContext: Record<string, unknown>, region: string, options: SynthOptions): void {
  const entry = join(PROJECT_ROOT, 'bin', 'voc-datalake.ts');
  // Never the CLI's marker from the calling shell: only a fake read makes this synth one the CLI runs. With a fake,
  // the AWS credential variables are dropped too (profile files and an instance role are not hidden: the fake
  // answers every name, so nothing reaches them).
  const dropped = options.deployedRead === undefined ? [CLI_VERSION_ENV] : [CLI_VERSION_ENV, ...AWS_CREDENTIAL_ENV];
  const callerEnv = Object.fromEntries(Object.entries(process.env).filter(([name]) => !dropped.includes(name)));
  const fake = options.deployedRead === undefined ? {} : {
    [CLI_VERSION_ENV]: 'synth-app', [FAKE_DEPLOYED_READ_ENV]: JSON.stringify(options.deployedRead),
  };
  const preload = options.deployedRead === undefined ? [] : ['-r', FAKE_DEPLOYED_READ_PRELOAD];
  try {
    // `ts-node/register` is a documented entry point; `ts-node/dist/bin` is
    // ts-node's internal file layout, and a minor release that reorganizes
    // dist/ would break both synth suites with a module-resolution error that
    // says nothing about the real cause. TS_NODE_PREFER_TS_EXTS is the env-var
    // form of the `--prefer-ts-exts` flag the bin shim used to take.
    execFileSync(
      process.execPath,
      ['-r', require.resolve('ts-node/register'), ...preload, entry],
      {
        cwd: PROJECT_ROOT,
        encoding: 'utf8',
        stdio: 'pipe',
        env: {
          ...callerEnv,
          ...fake,
          TS_NODE_PREFER_TS_EXTS: 'true',
          // (7.613.00) Compile only, never type-check: each synth type-checked the whole app again, about two thirds
          // of a synth's time (a 12-test file 45 s -> 13 s of tests), and six synths ran past 120 s at load 212. The
          // app's types are checked once, by validate.sh's "tsc: CDK app".
          TS_NODE_TRANSPILE_ONLY: 'true',
          CDK_OUTDIR: outdir,
          CDK_DEFAULT_ACCOUNT: SYNTH_ACCOUNT,
          CDK_DEFAULT_REGION: region,
          CDK_CONTEXT_JSON: JSON.stringify(fullContext),
        },
      },
    );
  } catch (error) {
    throw new SynthFailure(describeExecError(error));
  }
}

function describeExecError(error: unknown): string {
  if (!isRecord(error)) return String(error);
  const parts = [error.stdout, error.stderr, error.message]
    .filter((part): part is string => typeof part === 'string' && part.length > 0);
  return parts.join('\n');
}

/**
 * Every annotation in the assembly, gathered from the per-stack
 * `<stack>.metadata.json` files.
 *
 * Shape of one of those files (cloud assembly manifest v54):
 *
 *   { "/VocApiStack/Role/DefaultPolicy/Resource": [
 *       { "type": "aws:cdk:error", "data": "AwsSolutions-IAM5[...]: ..." } ] }
 *
 * `manifest.json` (v53 and earlier) is read too, so the collector survives the
 * manifest version moving in either direction — the failure mode being fixed
 * here is precisely that it silently found nothing. But the two sources are
 * ALTERNATIVES, not complements: a per-stack file wins for its own stack, and
 * the manifest is consulted only for stacks that have none. Reading both
 * additively would double every annotation on a manifest version that populated
 * both, which is invisible to the `toEqual([])` assertions and quietly wrong for
 * `nagFindings()` counts.
 */
function readAnnotations(outdir: string): SynthAnnotation[] {
  const annotations: SynthAnnotation[] = [];

  const collect = (stack: string, metadata: unknown): void => {
    if (!isRecord(metadata)) return;
    for (const [path, entries] of Object.entries(metadata)) {
      if (!Array.isArray(entries)) continue;
      for (const entry of entries) {
        if (!isRecord(entry) || typeof entry.type !== 'string') continue;
        const data = typeof entry.data === 'string' ? entry.data : JSON.stringify(entry.data ?? null);
        annotations.push({ stack, path, type: entry.type, data });
      }
    }
  };

  const suffix = '.metadata.json';
  const sideFiles = readdirSync(outdir).filter((file) => file.endsWith(suffix));
  const covered = new Set(sideFiles.map((file) => file.slice(0, -suffix.length)));
  for (const entry of sideFiles) {
    collect(entry.slice(0, -suffix.length), JSON.parse(readFileSync(join(outdir, entry), 'utf8')));
  }

  const manifest: unknown = JSON.parse(readFileSync(join(outdir, 'manifest.json'), 'utf8'));
  const artifacts = isRecord(manifest) && isRecord(manifest.artifacts) ? manifest.artifacts : {};
  for (const [stack, artifact] of Object.entries(artifacts)) {
    if (!covered.has(stack) && isRecord(artifact)) collect(stack, artifact.metadata);
  }

  return annotations;
}

/**
 * Read an already-synthesized cloud assembly.
 *
 * Exported so lib/test-support/synth-app.test.ts can point the collector at an
 * assembly whose findings it KNOWS about, which is the only way to tell "this
 * app is clean" apart from "this collector parses nothing".
 */
export function readAssembly(outdir: string): SynthResult {
  const stackNames = readdirSync(outdir)
    .filter((entry) => entry.endsWith('.template.json'))
    .map((entry) => entry.slice(0, -'.template.json'.length))
    .sort(byCodeUnit);

  const annotations = readAnnotations(outdir);

  const raw = (stackName: string): string =>
    readFileSync(join(outdir, `${stackName}.template.json`), 'utf8');

  return {
    outdir,
    stackNames,
    annotations,
    readsRealAnnotations: annotations.length > 0,
    template: (stackName) => {
      const parsed: unknown = JSON.parse(raw(stackName));
      if (!isRecord(parsed)) throw new Error(`${stackName}: template is not an object`);
      return parsed;
    },
    canonicalTemplate: (stackName) => raw(stackName)
      .replace(/\b[0-9a-f]{64}\b/g, '<ASSET_HASH>')
      // A Lambda version's logical id is `<fn>CurrentVersion<8 HEX><32-hex code hash>`
      // (SnapStart functions with -c snapStart=true, lib/utils/snapstart.ts): the suffix digests the code,
      // so it moves with every Python edit exactly like an asset hash.
      .replace(/(CurrentVersion[0-9A-F]{8})[0-9a-f]{32}\b/g, '$1<CODE_HASH>'),
  };
}
