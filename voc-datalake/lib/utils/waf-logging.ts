/**
 * AWS WAF traffic logs: one CloudWatch Logs group per web ACL, made only where a web ACL is (lib/utils/waf.ts, so
 * only with `-c enableWaf=true` or `-c performanceTier=true`).
 *
 * WAF writes one record per request it inspects: the time, the action and the terminating rule, the labels, the
 * client IP and country, the URI, the query string and the request headers (never the body). Two headers carry the
 * caller's credentials, `Authorization` (the Cognito token, an MCP token) and `Cookie`, so the logging configuration
 * redacts both: WAF writes `REDACTED` in their place. The group keeps {@link LOG_RETENTION} like every operational
 * log, and holds client IPs, which are personal data, for that long only.
 *
 * Cost: no fixed charge. WAF bills logging as vended log delivery to CloudWatch Logs, per GB delivered, plus the
 * group's storage (https://docs.aws.amazon.com/waf/latest/developerguide/logging-pricing.html,
 * https://aws.amazon.com/cloudwatch/pricing/), so it is part of the WAF opt-in rather than a flag of its own.
 *
 * WAF delivers only to a group whose name starts with {@link WAF_LOG_GROUP_PREFIX}, in the web ACL's own region and
 * account (a CLOUDFRONT ACL's group lives in us-east-1 beside it), named by its ARN WITHOUT the `:*` suffix
 * (https://docs.aws.amazon.com/waf/latest/developerguide/logging-cw-logs.html). When the logging configuration is
 * put, WAF adds the CloudWatch Logs resource policy that lets its log delivery write, with the deploying role's
 * permissions (`logs:PutResourcePolicy`, `logs:CreateLogDelivery`: CDK's CloudFormation execution role holds them).
 */
import * as cdk from 'aws-cdk-lib';
import * as logs from 'aws-cdk-lib/aws-logs';
import * as wafv2 from 'aws-cdk-lib/aws-wafv2';

import { logGroupArn } from './lambda-log-grants';
import { LOG_RETENTION } from './log-retention';

/** The name every WAF log group must start with. */
export const WAF_LOG_GROUP_PREFIX = 'aws-waf-logs-';

/** The request headers that carry credentials (case-insensitive in WAF): never written to a WAF log. */
export const WAF_REDACTED_HEADERS = ['authorization', 'cookie'] as const;

/** A WAF log group's name: {@link WAF_LOG_GROUP_PREFIX} then a stack's `uniqueName(...)`. */
export function wafLogGroupName(uniqueName: string): string {
  return `${WAF_LOG_GROUP_PREFIX}${uniqueName}`;
}

/**
 * Logs `webAcl`'s traffic to a new group `logGroupName` (made with {@link wafLogGroupName}): `<aclId>Logging` beside
 * the ACL, the credential headers redacted, and the group `<aclId>Logs` in `logGroupStack` (the ACL's own stack by
 * default; an earlier stack of the same account and region may hold it: VocCoreStack holds the API ACL's, off
 * VocApiStack's resource budget, 8.00.00). The configuration names the group by its ARN, built from the name, so no
 * export crosses the stacks; the dependency only orders them, as they already are.
 */
export function logWebAcl(stack: cdk.Stack, webAcl: wafv2.CfnWebACL, aclId: string, logGroupName: string,
  logGroupStack: cdk.Stack = stack): void {
  if (!logGroupName.startsWith(WAF_LOG_GROUP_PREFIX)) {
    throw new Error(`${aclId}: a WAF log group's name must start with ${WAF_LOG_GROUP_PREFIX}, not ${logGroupName}`);
  }
  if (logGroupStack.account !== stack.account || logGroupStack.region !== stack.region) {
    throw new Error(`${aclId}: WAF delivers only to a log group in the web ACL's own account and region`);
  }
  const logGroup = new logs.LogGroup(logGroupStack, `${aclId}Logs`, {
    logGroupName,
    retention: LOG_RETENTION,
    removalPolicy: cdk.RemovalPolicy.DESTROY,
  });
  const logging = new wafv2.CfnLoggingConfiguration(stack, `${aclId}Logging`, {
    resourceArn: webAcl.attrArn,
    logDestinationConfigs: [logGroupArn(stack, logGroupName)],
    redactedFields: WAF_REDACTED_HEADERS.map((name) => ({ singleHeader: { Name: name } })),
  });
  // The ARN is built from the name, so the group must exist before WAF checks the destination.
  logging.node.addDependency(logGroup);
}
