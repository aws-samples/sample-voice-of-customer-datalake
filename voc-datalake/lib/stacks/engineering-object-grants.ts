/**
 * A role's object grants in the engineering workspace bucket under engineering keys (core-buckets.ts
 * `engineeringObjectArns`: each pattern under every scope an engineering grant names), one statement per grant in the
 * order given, and the one IAM5 acknowledgement they share (the keys are known only at run time). The report builder
 * (engineering-bus.ts) and the coach's benchmark step (engineering-benchmark-grants.ts) make theirs here.
 */
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as s3 from 'aws-cdk-lib/aws-s3';

import { engineeringObjectArns, type EngineeringKeys } from './core-buckets';
import { acknowledgeNag, resourceFinding } from '../utils/nag-ack';

/** One statement: its sid, its one S3 action and the engineering keys it holds to. */
interface EngineeringObjectGrant {
  readonly sid: string;
  readonly action: 's3:GetObject' | 's3:PutObject';
  readonly keys: (keys: EngineeringKeys) => string;
}

/** Grant `role` each of `grants` on `bucket`, then acknowledge them all with `reason` (the module comment). */
export function grantEngineeringObjects(role: iam.Role, bucket: s3.IBucket, grants: readonly EngineeringObjectGrant[],
  reason: string): void {
  const granted = grants.map((grant) => ({ grant, arns: engineeringObjectArns(role, bucket, grant.keys) }));
  for (const { grant, arns } of granted) {
    role.addToPrincipalPolicy(new iam.PolicyStatement({ sid: grant.sid, actions: [grant.action], resources: arns }));
  }
  acknowledgeNag(role, [{ id: 'AwsSolutions-IAM5', reason, findings: granted.flatMap(({ arns }) => arns).map(resourceFinding) }]);
}
