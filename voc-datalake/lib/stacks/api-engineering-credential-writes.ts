/**
 * The agents API's credential writes (moved from api-assistant-lambdas.ts in 7.615.00): the repository connections'
 * credentials, the fine-grained connections' write tokens and (7.615.00) the Kiro API key, each an SSM SecureString
 * written and never read back by the API.
 */
import * as cdk from 'aws-cdk-lib';
import type * as iam from 'aws-cdk-lib/aws-iam';
import { grantParameters } from '../utils/parameter-grants';
import type { ApiStackContext } from './api-context';
import { coreStackOf } from './api-core-policies';
import {
  engineeringParameterArns, engineeringParameterPrefix, engineeringTokenParameterArns, engineeringTokenParameterPrefix,
} from './engineering-broker';
import { grantKiroKeyWrites } from './engineering-kiro';

/**
 * The repository connections' credentials (`PUT`/`DELETE /agents/engineering/connections/<id>`,
 * lambda/engineering/connectors/connections.py): `ssm:PutParameter` and `ssm:DeleteParameter` on exactly the connections'
 * parameters (`/[<prefix>-]voc/engineering/*`, the path the broker reads: engineering-broker.ts) and, since 7.60.00, the
 * fine-grained connections' write tokens (`/[<prefix>-]voc/engineering-token/*`, which only the broker reads), and
 * `kms:Encrypt` and `kms:GenerateDataKey` on the stack's key only through SSM and only for those parameters (SSM names
 * the parameter in the encryption context). Never `ssm:GetParameter`: the Agents API writes a credential or a token and
 * cannot read it back. The two prefixes, for the role's env. (Statements only, on the existing role: 7.60.00 adds no
 * resource to VocApiStack.)
 */
export function grantEngineeringCredentialWrites(ctx: ApiStackContext, role: iam.Role): Record<string, string> {
  const stack = cdk.Stack.of(role);
  grantParameters(role, ctx.props.kmsKey, {
    sid: 'ConnectionCredentialWrites', keySid: 'ConnectionCredentialKey', actions: ['ssm:PutParameter', 'ssm:DeleteParameter'],
    keyActions: ['kms:Encrypt', 'kms:GenerateDataKey'],
    parameters: [engineeringParameterArns(stack, ctx.deploymentPrefix), engineeringTokenParameterArns(stack, ctx.deploymentPrefix)],
    reason: 'One SecureString per repository connection (and per fine-grained token connection\'s write token), named '
      + 'by an administrator at run time, so the writes are scoped to the connections\' and the write tokens\' paths '
      + '(/[<prefix>-]voc/engineering/*, /[<prefix>-]voc/engineering-token/*): put and delete only, never a read',
  });
  return {
    ENGINEERING_PARAMETER_PREFIX: engineeringParameterPrefix(ctx.deploymentPrefix),
    ENGINEERING_TOKEN_PARAMETER_PREFIX: engineeringTokenParameterPrefix(ctx.deploymentPrefix),
    // The Kiro API key, stored from the browser, in a managed policy of its own (7.615.00, engineering-kiro.ts).
    ...grantKiroKeyWrites(role, ctx.props.kmsKey, engineeringParameterPrefix(ctx.deploymentPrefix), coreStackOf(ctx)),
  };
}
