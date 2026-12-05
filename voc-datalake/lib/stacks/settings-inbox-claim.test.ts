/**
 * E1 (docs/multi-workspace.md, "Email intake per workspace"): the settings API claims a workspace inbox's address in
 * voc-workspaces, `INBOX#{local}` / `META` (lambda/shared/workspace_routing.py claim_inbox, release_inbox): a
 * conditional PutItem and DeleteItem held to `INBOX#*`, and nothing else of that partition (no read, Query or Scan).
 */
import { describe, it, expect } from 'vitest';
import { apiTemplate, policyStatementsOf } from '../test-support/api-stack-template';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { byCodeUnit } from '../utils/compare';
import { INBOX_CLAIM_PARTITION } from './api-data-lambdas';

describe('SettingsLambdaRole claims a workspace inbox\'s address', () => {
  const inboxStatements = () => policyStatementsOf(apiTemplate(), 'SettingsLambdaRole')
    .filter((s) => s.resource.includes('Workspaces') && JSON.stringify(s.condition ?? {}).includes('INBOX#'));

  it('puts and deletes INBOX#* only, in one statement', () => {
    const shapes = inboxStatements().map((s) => ({ actions: [...s.actions].sort(byCodeUnit), condition: s.condition }));
    expect(shapes).toStrictEqual([{
      actions: ['dynamodb:DeleteItem', 'dynamodb:PutItem'],
      condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [INBOX_CLAIM_PARTITION] } },
    }]);
  }, SYNTH_TIMEOUT_MS);

  it('names the partition the Python code builds', () => {
    expect(INBOX_CLAIM_PARTITION).toBe('INBOX#*');
  });
});
