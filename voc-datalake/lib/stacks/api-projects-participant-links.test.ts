/**
 * The projects API's reach into voc-participants (7.558.00, TENETS.md D5): a project's delete removes its links to
 * lists and people, and nothing else of the table (lib/stacks/api-projects-participant-links.ts). Since 8.00.00 its
 * customer-managed policy is VocCoreStack's (the table's stack), the role attaching it by importing its ARN.
 */
import { describe, expect, it } from 'vitest';

import { apiTemplate, policyStatementsOf, serviceEnvironment } from '../test-support/api-stack-template';
import { corePolicyIdsOf, coreTemplateOf } from '../test-support/core-held-policies';
import { IamPolicySchema, statementActions } from '../test-support/iam-statements';
import { byCodeUnit } from '../utils/compare';
import { WORKSPACE_ID_PATTERN } from './core-buckets';

const ONE_ID = `WS#${WORKSPACE_ID_PATTERN}#`;

describe('ProjectsLambdaRole on voc-participants: a deleted project\'s links only', () => {
  const policyEntry = () => Object.entries(coreTemplateOf(apiTemplate()).findResources('AWS::IAM::ManagedPolicy'))
    .find(([id]) => id.startsWith('ProjectsParticipantLinksPolicy'));
  const statements = () => IamPolicySchema.parse(policyEntry()?.[1]).Properties.PolicyDocument.Statement;
  // The Allows; the audit-row guard's Deny, which every policy writing a table carries, is pinned below.
  const participants = () => statements().filter((s) => (s.Effect ?? 'Allow') === 'Allow')
    .map((s) => ({ actions: [...statementActions(s)].sort(byCodeUnit), resource: JSON.stringify(s.Resource),
      condition: s.Condition }));

  it('reads a project\'s link keys and removes the project from a list\'s or person\'s project_ids', () => {
    const links = ['PROJECT#*', `${ONE_ID}PROJECT#*`];
    const linked = ['LIST#*', 'PERSON#*', `${ONE_ID}LIST#*`, `${ONE_ID}PERSON#*`];
    const nothingBack = { StringEqualsIfExists: { 'dynamodb:ReturnValues': ['NONE'] } };
    expect(participants().map(({ actions, condition }) => ({ actions, condition }))).toStrictEqual([
      { actions: ['dynamodb:Query'], condition: {
        'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': links },
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk'] },
        StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' } } },
      { actions: ['dynamodb:UpdateItem'], condition: {
        'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': linked },
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'project_ids'] }, ...nothingBack } },
    ]);
  });

  it('is the projects role\'s own policy, attached by it alone, the link\'s delete alone inline', () => {
    const entry = policyEntry();
    expect(entry, 'no ProjectsParticipantLinksPolicy').toBeDefined();
    const attached = Object.keys(apiTemplate().findResources('AWS::IAM::Role'))
      .filter((id) => entry !== undefined && corePolicyIdsOf(apiTemplate(), id).includes(entry[0]))
      .map((id) => id.replace(/[0-9A-F]{8}$/, ''));
    expect(attached).toStrictEqual(['ProjectsLambdaRole']);
    // The audit-row guard (lib/utils/audit-row-guard.ts): no write of the policy reaches an `AUDIT#` row.
    expect(statements().filter((s) => s.Effect === 'Deny')).toHaveLength(1);
    expect(policyStatementsOf(apiTemplate(), 'ProjectsLambdaRoleDefaultPolicy')
      .filter((statement) => statement.resource.includes('Participants'))
      .map(({ actions, condition }) => ({ actions, condition }))).toStrictEqual([
      { actions: ['dynamodb:DeleteItem'], condition: {
        'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['PROJECT#*', `${ONE_ID}PROJECT#*`] },
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk'] },
        StringEqualsIfExists: { 'dynamodb:ReturnValues': ['NONE'] } } }]);
  });

  it('is VocCoreStack\'s, the table\'s stack: none in VocApiStack (its resource budget)', () => {
    expect(Object.keys(apiTemplate().findResources('AWS::IAM::ManagedPolicy'))
      .filter((id) => id.startsWith('ProjectsParticipantLinksPolicy'))).toStrictEqual([]);
  });

  it('names the table itself, never an index, and the function knows its name', () => {
    expect(participants().map((statement) => statement.resource)
      .every((resource) => !resource.includes('/index/') && !resource.includes('*'))).toBe(true);
    expect(serviceEnvironment(apiTemplate(), 'voc-projects-api')).toHaveProperty('PARTICIPANTS_TABLE');
  });
});
