/**
 * Every Lambda function gets a managed log group with a retention period.
 *
 * Our own functions set one (`LOG_RETENTION` below, used by lib/utils/worker-lambda.ts and the api-*
 * builders), but the functions CDK creates for us — custom resource providers (S3 auto-delete, cross-region
 * export reader/writer), the bucket-notifications handler, BucketDeployment's singleton — set no
 * `LoggingConfig`. Lambda then creates `/aws/lambda/<name>` itself on first invocation with NO retention,
 * so their logs never expire (found in the 5.25.03 logging audit: 7 such groups in production).
 *
 * The aspect gives every such function a stack-owned log group with our retention, and then lets EVERY
 * function's role write to its own group only (lib/utils/lambda-log-grants.ts: CreateLogStream + PutLogEvents on
 * that group, in place of the AWSLambdaBasicExecutionRole managed policy, cdk-nag AwsSolutions-IAM4).
 *
 * The cross-region export reader/writer providers (`crossRegionReferences`) are added while CDK resolves the
 * references between stacks, after the aspects ran but before it validates the tree. The aspect therefore also
 * registers a validation on every stack, which reports nothing and gives such a late function its group the same way
 * (CDK's own CustomResourceProvider finishes its roles from a validation too). Until 8.00.00 their
 * `/aws/lambda/...` groups had no retention and needed a manual `aws logs put-retention-policy`.
 */
import * as cdk from 'aws-cdk-lib';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as logs from 'aws-cdk-lib/aws-logs';
import type { IConstruct } from 'constructs';

import { grantOwnLogGroupWrites, namedLogGroupArn } from './lambda-log-grants';

/**
 * How long EVERY operational log is kept: Lambda, API Gateway access and Step Functions log groups alike
 * (owner decision 2026-11-01: 30 days for every operational log, kept simple, one number). Audit evidence
 * lives in DynamoDB audit rows (`AUDIT#retention`, the MCP token audit, the erasure jobs), not in logs.
 * Every `logs.LogGroup` in lib/ uses this constant; do not pick a number per group.
 */
export const LOG_RETENTION = logs.RetentionDays.ONE_MONTH;

/**
 * A Lambda function that names no log group: an L1 `CfnFunction` without `loggingConfig`, or a
 * custom-resource provider's raw `CfnResource` of that type (CDK never gives those a LoggingConfig).
 */
function withoutLogGroup(node: IConstruct): cdk.CfnResource | undefined {
  if (node instanceof lambda.CfnFunction) return node.loggingConfig === undefined ? node : undefined;
  return cdk.CfnResource.isCfnResource(node) && node.cfnResourceType === 'AWS::Lambda::Function' ? node : undefined;
}

/** The functions already given a group: the group is set as an override, which `withoutLogGroup` cannot see. */
const given = new WeakSet<cdk.CfnResource>();

/**
 * The stacks the protected-retention aspect visited (below). A group made after the aspects ran is never visited by
 * it, so `giveLogGroup` retains it itself when its stack is one of these.
 */
const protectedStacks = new WeakSet<cdk.Stack>();

/** Give `fn` a stack-owned log group with our retention, and let its role write to that group only. */
function giveLogGroup(fn: cdk.CfnResource): void {
  if (given.has(fn)) return;
  given.add(fn);
  // Path-unique id: several CDK providers share a short id ('Resource', 'Handler') in one stack.
  const group = new logs.LogGroup(fn.stack, `${cdk.Names.uniqueId(fn)}LogGroup`, {
    retention: LOG_RETENTION,
    removalPolicy: protectedStacks.has(fn.stack) ? cdk.RemovalPolicy.RETAIN : cdk.RemovalPolicy.DESTROY,
  });
  fn.addPropertyOverride('LoggingConfig.LogGroup', group.logGroupName);
  grantOwnLogGroupWrites(fn, group.logGroupArn);
}

/** The stacks whose late functions are already watched for. */
const watched = new WeakSet<cdk.Stack>();

/**
 * The functions CDK adds after the aspects ran (the cross-region export reader and writer, see the module comment)
 * exist once the tree is validated: a validation on `stack` gives each of its own a group then. It finds no error.
 */
function watchLateFunctions(stack: cdk.Stack): void {
  if (watched.has(stack)) return;
  watched.add(stack);
  stack.node.addValidation({
    validate: () => {
      for (const node of stack.node.findAll()) {
        const fn = withoutLogGroup(node);
        if (fn !== undefined && fn.stack === stack) giveLogGroup(fn);
      }
      return [];
    },
  });
}

class LambdaLogRetentionAspect implements cdk.IAspect {
  visit(node: IConstruct): void {
    if (node instanceof cdk.Stack) {
      watchLateFunctions(node);
      return;
    }
    if (node instanceof lambda.CfnFunction) {
      const named = namedLogGroupArn(node);
      if (named !== undefined) {
        grantOwnLogGroupWrites(node, named);
        return;
      }
    }
    const fn = withoutLogGroup(node);
    if (fn !== undefined) giveLogGroup(fn);
  }
}

/** Apply to the app (bin/voc-datalake.ts): every stack's functions end up with a retained log group. */
export function applyLambdaLogRetention(scope: IConstruct): void {
  cdk.Aspects.of(scope).add(new LambdaLogRetentionAspect());
}

/**
 * Production log retention (`protectData`, on by default; WA SEC04-BP01 / SEC10-BP03, finding OPS-6).
 *
 * A protected deployment keeps the same 30 days as every other log (`LOG_RETENTION`; owner decision
 * 2026-11-01: one retention for every operational log, kept simple; audit evidence lives in DynamoDB
 * audit rows, not in logs; until 5.74.00 this was 365 days), but RETAINS each log group on stack
 * deletion, so a teardown does not erase the last 30 days of evidence. An unprotected deployment
 * (`-c protectData=false`, demos) deletes its log groups with the stacks. Storage is pay-per-use;
 * nothing is billed for the setting itself.
 */
class ProtectedLogRetentionAspect implements cdk.IAspect {
  visit(node: IConstruct): void {
    if (node instanceof cdk.Stack) protectedStacks.add(node);
    if (!(node instanceof logs.CfnLogGroup)) return;
    // Every group already gets LOG_RETENTION; this also catches a group created without it (belt and braces).
    node.retentionInDays = LOG_RETENTION;
    node.applyRemovalPolicy(cdk.RemovalPolicy.RETAIN);
  }
}

/** Apply to the app after `applyLambdaLogRetention` (bin/voc-datalake.ts); a no-op unless `protected`. */
export function applyProtectedLogRetention(scope: IConstruct, isProtected: boolean): void {
  if (isProtected) cdk.Aspects.of(scope).add(new ProtectedLogRetentionAspect());
}
