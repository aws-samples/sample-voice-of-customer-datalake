/**
 * The workspace delete's grants in SSM Parameter Store (workspace-delete-worker.ts), each held to one workspace id's
 * shape (`WORKSPACE_ID_PATTERN`): its plugin credentials (`grantCredentials`, decision 19), its own segments of the
 * engineering parameters' paths (`grantEngineeringParameters`, 8.00.00 W7d), and an explicit Deny of every other
 * parameter delete (`denyOtherParameterDeletes`). Names only: kms:Decrypt through SSM is denied, so no value is read.
 */
import * as cdk from 'aws-cdk-lib';
import * as iam from 'aws-cdk-lib/aws-iam';

import { acknowledgeNag, resourceFinding } from '../utils/nag-ack';
import { WORKSPACE_ID_PATTERN } from './core-buckets';
import {
  engineeringDeletedParameters, engineeringListedSegments, parameterArn, type WorkspaceDeleteEngineering,
} from './workspace-delete-engineering';

const ONE = WORKSPACE_ID_PATTERN;

/** One workspace id's plugin credentials path (`voc/ws/{id}/credentials`, decision 19), without its leading `/`. */
const credentialsPath = (parameterBasePath: string) => `${parameterBasePath}/${ONE}/credentials`;

/** The `credentials` grant: one workspace's credentials path listed and its parameters deleted, never read. */
export function grantCredentials(stack: cdk.Stack, role: iam.Role, parameterBasePath: string): void {
  const path = credentialsPath(parameterBasePath);
  const arn = (name: string) => parameterArn(stack, name);
  // Listed WithDecryption=False, and kms:Decrypt through SSM denied outright (the role's kmsKey grant would
  // otherwise allow it, should the parameters ever share that key): no value can be read.
  role.addToPolicy(new iam.PolicyStatement({ actions: ['ssm:GetParametersByPath'], resources: [arn(path)] }));
  role.addToPolicy(new iam.PolicyStatement({ actions: ['ssm:DeleteParameters'], resources: [arn(`${path}/*`)] }));
  role.addToPolicy(new iam.PolicyStatement({ effect: iam.Effect.DENY,
    actions: ['kms:Decrypt'], resources: ['*'],
    conditions: { StringEquals: { 'kms:ViaService': `ssm.${stack.region}.amazonaws.com` } } }));
  acknowledgeNag(role, [{
    id: 'AwsSolutions-IAM5',
    reason: 'A workspace\'s hard delete deletes that workspace\'s plugin credentials parameters (voc/ws/{ws}/'
      + 'credentials/{plugin}, decision 19), the path built from the job row\'s workspace only; one workspace id '
      + 'segment of this deployment\'s path, listed without decryption, kms:Decrypt through SSM denied',
    findings: [resourceFinding(arn(`${path}/*`))],
  }]);
}

/**
 * The `engineeringAgents` grant's SSM half (workspace-delete-worker.ts `grantEngineeringAgents`): each of a
 * workspace's own segments listed by its exact path (names only) and what is under them deleted; the deployment's
 * paths whole only with -c engineeringWorkspace (workspace-delete-engineering.ts `engineeringDeletedParameters`).
 */
export function grantEngineeringParameters(stack: cdk.Stack, role: iam.Role, engineering: WorkspaceDeleteEngineering): void {
  const segments = engineeringListedSegments(stack, engineering);
  role.addToPolicy(new iam.PolicyStatement({ actions: ['ssm:GetParametersByPath'], resources: segments }));
  const parameters = engineeringDeletedParameters(stack, engineering);
  role.addToPolicy(new iam.PolicyStatement({ actions: ['ssm:DeleteParameters'], resources: parameters }));
  acknowledgeNag(role, [{
    id: 'AwsSolutions-IAM5',
    reason: 'A workspace\'s hard delete lists and deletes every engineering credential under its own segment of the '
      + 'engineering parameters\' paths (ws/{id}/, one workspace id\'s shape; with -c engineeringWorkspace also the '
      + 'deployment-named ones its own rows name), names only, kms:Decrypt through SSM denied, and every other '
      + 'parameter delete explicitly denied',
    findings: parameters.map((parameter) => resourceFinding(parameter)),
  }]);
}

/**
 * (8.00.00, W7d) An explicit Deny of every parameter delete (`ssm:DeleteParameter` and `ssm:DeleteParameters`, each
 * authorized on its own) outside what the job deletes: one workspace id's plugin credentials (`grantCredentials`) and,
 * with the engineering agents, everything under a workspace's own engineering segments (`…/ws/<id>/*`;
 * `engineeringDeletedParameters`, the deployment's two paths whole only with -c engineeringWorkspace). So no other
 * statement, of this role or one attached later, lets it delete the deployment's own parameters (its Kiro key, its
 * connections' and Apps' credentials, every other path of the account).
 */
export function denyOtherParameterDeletes(stack: cdk.Stack, role: iam.Role, parameterBasePath: string,
  engineering: WorkspaceDeleteEngineering | undefined): void {
  const allowed = [parameterArn(stack, `${credentialsPath(parameterBasePath)}/*`),
    ...(engineering === undefined ? [] : engineeringDeletedParameters(stack, engineering))];
  role.addToPolicy(new iam.PolicyStatement({ effect: iam.Effect.DENY,
    actions: ['ssm:DeleteParameter', 'ssm:DeleteParameters'], notResources: allowed }));
}
