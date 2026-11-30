/**
 * The knowledge routes' approver names (the KB-1 P3, lambda/shared/person_names.py): with -c engineeringAgents=true the
 * Agents API answers who approved a knowledge pack or decided a tenets version by the name the user pool holds now
 * (a `sub = "<id>"` filter, one call per person, kept a few minutes per container). `cognito-idp:ListUsers` on the
 * deployment's one user pool, nothing else of Cognito. The stores keep the sub alone; no name is ever written.
 */
import type * as cognito from 'aws-cdk-lib/aws-cognito';
import * as iam from 'aws-cdk-lib/aws-iam';

/** The grant, on the agents API's role; returns the environment that names the pool (set only beside the grant). */
export function grantApproverNames(role: iam.IRole, userPool: cognito.IUserPool): Record<string, string> {
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'ApproverNames', actions: ['cognito-idp:ListUsers'], resources: [userPool.userPoolArn],
  }));
  return { APPROVER_NAMES_USER_POOL_ID: userPool.userPoolId };
}
