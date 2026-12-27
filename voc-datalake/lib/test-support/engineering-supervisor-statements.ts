/**
 * The engineering runtime supervisor role's IAM statements, parsed, for the runtime's specs
 * (lib/stacks/engineering-runtime.test.ts and engineering-runtime-learning.test.ts, split for their size).
 */
import { Match, type Template } from 'aws-cdk-lib/assertions';
import { z } from 'zod';

import { ONE_WORKSPACE } from './iam-conditions';

/** The repositories' partitions in every scope a grant names (8.00.00: `default` and one workspace id's exact shape;
 *  never the agent memory's `WS#<ws>#AMEM#REPO#…`, core-buckets.test.ts). */
export const REPO_PARTITIONS = ['WS#default#REPO#*', `WS#${ONE_WORKSPACE}#REPO#*`];

/** An IAM statement, as far as these specs read one. */
export const StatementsSchema = z.array(z.looseObject({
  Sid: z.string().optional(),
  Resource: z.unknown().optional(),
  Condition: z.looseObject({ StringLike: z.looseObject({ 's3:prefix': z.array(z.string()).optional() }).optional() })
    .optional(),
}));

/** The supervisor role's statements, parsed: its inline policies' and the managed ones CDK moves a long one's into. */
export function supervisorStatementsOf(template: Template): z.infer<typeof StatementsSchema> {
  const roles = { Properties: { Roles: Match.arrayWith([{ Ref: Match.stringLikeRegexp('EngineeringSupervisorRole') }]) } };
  const policies = [...Object.values(template.findResources('AWS::IAM::Policy', roles)),
    ...Object.values(template.findResources('AWS::IAM::ManagedPolicy', roles))];
  return StatementsSchema.parse(policies.flatMap((policy) => z.looseObject({
    Properties: z.looseObject({ PolicyDocument: z.looseObject({ Statement: z.array(z.unknown()) }) }),
  }).parse(policy).Properties.PolicyDocument.Statement));
}
