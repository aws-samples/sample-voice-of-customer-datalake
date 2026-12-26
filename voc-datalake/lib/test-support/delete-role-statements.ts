/**
 * voc-workspace-delete's role statements, raw (`NotResource` kept): its inline policy and the managed ones CDK moves its
 * statements to (workspace-delete-parameters.test.ts, workspace-delete-kiro.test.ts).
 */
import type { Template } from 'aws-cdk-lib/assertions';
import { z } from 'zod';

import { IamAnyPolicySchema, RawIamStatementSchema } from './iam-statements';
import { findWorkerFunction } from './worker-function';

const RawPolicySchema = z.object({ Type: IamAnyPolicySchema.shape.Type, Properties: z.object({
  Roles: z.array(z.unknown()).optional(), PolicyDocument: z.object({ Statement: z.array(RawIamStatementSchema) }) }) });
export type RawStatement = z.infer<typeof RawIamStatementSchema>;

/** Every statement of the delete role's policies, raw (`NotResource` kept). */
export function deleteRoleStatements(template: Template): RawStatement[] {
  const role = String(findWorkerFunction(template, 'voc-workspace-delete-').Role['Fn::GetAtt'][0]);
  return [...Object.values(template.findResources('AWS::IAM::Policy')),
    ...Object.values(template.findResources('AWS::IAM::ManagedPolicy'))]
    .map((resource) => RawPolicySchema.parse(resource).Properties)
    .filter((properties) => (properties.Roles ?? []).some((attached) => JSON.stringify(attached) === JSON.stringify({ Ref: role })))
    .flatMap((properties) => properties.PolicyDocument.Statement);
}

