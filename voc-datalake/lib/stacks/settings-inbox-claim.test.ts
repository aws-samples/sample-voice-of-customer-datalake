/**
 * E1 (docs/multi-workspace.md, "Email intake per workspace"): the settings API claims a workspace inbox's address in
 * voc-aggregates, `EMAIL_INBOX#{local}` / `META` (lambda/shared/workspace_routing.py claim_inbox, release_inbox), as a
 * room vote's route: its put is the role's PutItem on its settings table, its delete the role's one scoped DeleteItem
 * beside the morning brief's subscriber row. It writes nothing in voc-workspaces, and adds no policy of its own.
 */
import { describe, it, expect } from 'vitest';
import { apiTemplate, policyStatementsOf } from '../test-support/api-stack-template';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { INBOX_CLAIM_PARTITION } from '../utils/inbox-claims';

describe('SettingsLambdaRole claims a workspace inbox\'s address in voc-aggregates', () => {
  const statements = () => policyStatementsOf(apiTemplate(), 'SettingsLambdaRole');

  it('deletes only the brief\'s subscriber rows and the inbox claims there, in one statement', () => {
    const deletes = statements().filter((s) => s.actions.includes('dynamodb:DeleteItem'));
    expect(deletes.map((s) => ({ table: s.resource.includes('Aggregates'), actions: s.actions, condition: s.condition })))
      .toStrictEqual([{
        table: true, actions: ['dynamodb:DeleteItem'],
        condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['BRIEFSUB', INBOX_CLAIM_PARTITION] } },
      }]);
  }, SYNTH_TIMEOUT_MS);

  it('writes nothing in voc-workspaces and holds no managed policy for the claim', () => {
    const template = apiTemplate();
    expect(policyStatementsOf(template, 'SettingsLambdaRole')
      .filter((s) => s.resource.includes('Workspaces') && s.actions.some((a) => /Put|Delete|Update|Write/.test(a))))
      .toStrictEqual([]);
    expect(Object.keys(template.findResources('AWS::IAM::ManagedPolicy'))
      .filter((id) => id.startsWith('SettingsInboxClaim'))).toStrictEqual([]);
  }, SYNTH_TIMEOUT_MS);

  it('names the partition the Python code builds', () => {
    expect(INBOX_CLAIM_PARTITION).toBe('EMAIL_INBOX#*');
  });
});
