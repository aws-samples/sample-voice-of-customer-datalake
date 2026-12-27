/**
 * The projects API's table grants (8.00.00, G148; api-projects-tables.ts): its reads, exactly those its code makes, in
 * VocCoreStack's policy and none inline, and its voc-projects and voc-jobs writes pinned by `dynamodb:LeadingKeys` to
 * the partition families it writes (audited against the code by lambda/api/test/test_projects_write_families.py).
 */
import type { Template } from 'aws-cdk-lib/assertions';
import { beforeAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import { apiTemplate, policyStatementsOf } from '../test-support/api-stack-template';
import { corePolicyIdsOf, corePolicyStatementsOf } from '../test-support/core-held-policies';
import { sourceStringConstant } from '../test-support/cross-language-invariants';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { byCodeUnit } from '../utils/compare';
import {
  FEEDBACK_ID_INDEX, PROJECTS_API_JOB_FAMILIES, PROJECTS_API_JOB_PARTITIONS, PROJECTS_API_PROJECT_FAMILIES,
  PROJECTS_API_PROJECT_PARTITIONS, PROJECTS_API_TABLE_READS_POLICY_ID, PROJECTS_API_WORKSPACE_JOB_FAMILIES,
  PROJECTS_API_WORKSPACE_PROJECT_FAMILIES,
} from './api-projects-tables';

const ROLE = 'ProjectsLambdaRole';
const ONE_WORKSPACE = `ws_${'?'.repeat(26)}`;
const READS = new Set(['dynamodb:BatchGetItem', 'dynamodb:ConditionCheckItem', 'dynamodb:DescribeTable',
  'dynamodb:GetItem', 'dynamodb:GetRecords', 'dynamodb:GetShardIterator', 'dynamodb:Query', 'dynamodb:Scan']);
const WRITES = new Set(['dynamodb:PutItem', 'dynamodb:UpdateItem', 'dynamodb:DeleteItem', 'dynamodb:BatchWriteItem']);

/** A statement as the cases read it: its actions, its `Resource` serialized and its `Condition`. */
interface Statement { readonly actions: string[]; readonly resource: string; readonly condition: unknown }

/** The statements of the role's VocCoreStack reads policy, read in the dependency stack's template. */
function coreReads(template: Template): Statement[] {
  return corePolicyStatementsOf(template, ROLE, [PROJECTS_API_TABLE_READS_POLICY_ID]).map((statement) => ({
    actions: [statement.Action].flat(), resource: JSON.stringify(statement.Resource), condition: statement.Condition,
  }));
}

/** The sorted, de-duplicated actions of `statements` on the table `table` (its fixture id) that are in `among`. */
function actionsOn(statements: readonly Statement[], table: string, among: ReadonlySet<string>): string[] {
  return [...new Set(statements.filter((statement) => statement.resource.includes(table))
    .flatMap((statement) => statement.actions).filter((action) => among.has(action)))].sort(byCodeUnit);
}

/** The `dynamodb:LeadingKeys` of each statement that writes `table`, sorted (none: an unconditioned write). */
function writeScopes(statements: readonly Statement[], table: string): (string[] | undefined)[] {
  return statements
    .filter((statement) => statement.resource.includes(table) && statement.actions.some((action) => WRITES.has(action)))
    .map((statement) => {
      const keys = leadingKeysOf(statement.condition);
      return keys === undefined ? undefined : [...keys].sort(byCodeUnit);
    });
}

const LeadingKeysSchema = z.looseObject({
  'ForAllValues:StringLike': z.looseObject({ 'dynamodb:LeadingKeys': z.array(z.string()) }),
});

/** A condition's `ForAllValues:StringLike` `dynamodb:LeadingKeys`, if it holds one. */
function leadingKeysOf(condition: unknown): string[] | undefined {
  return LeadingKeysSchema.safeParse(condition).data?.['ForAllValues:StringLike']['dynamodb:LeadingKeys'];
}

describe('the projects API\'s table grants', { timeout: SYNTH_TIMEOUT_MS }, () => {
  let template: Template;
  let core: Statement[];
  let inline: Statement[];
  beforeAll(() => {
    template = apiTemplate();
    core = coreReads(template);
    inline = policyStatementsOf(template, ROLE);
  }, SYNTH_TIMEOUT_MS);

  it('attaches the role to its VocCoreStack reads policy, by importing its ARN', () => {
    expect(corePolicyIdsOf(template, ROLE).map((id) => id.replace(/[0-9A-F]{8}$/, '')))
      .toContain(PROJECTS_API_TABLE_READS_POLICY_ID);
  });

  it.each([
    ['Feedback', ['dynamodb:BatchGetItem', 'dynamodb:DescribeTable', 'dynamodb:GetItem', 'dynamodb:Query', 'dynamodb:Scan']],
    ['Aggregates', ['dynamodb:GetItem', 'dynamodb:Query']],
    ['Projects', ['dynamodb:BatchGetItem', 'dynamodb:ConditionCheckItem', 'dynamodb:GetItem', 'dynamodb:Query']],
    ['Jobs', ['dynamodb:GetItem', 'dynamodb:Query']],
  ])('reads %s with exactly the reads its code makes, in VocCoreStack\'s policy', (table, reads) => {
    expect(actionsOn(core, table, READS)).toStrictEqual(reads);
  });

  it('holds no table read inline and no write in the reads policy', () => {
    for (const table of ['Feedback', 'Aggregates', 'Projects', 'Jobs']) {
      expect(actionsOn(inline, table, READS), table).toStrictEqual([]);
    }
    expect(core.flatMap((statement) => statement.actions).filter((action) => WRITES.has(action))).toStrictEqual([]);
  });

  it('scans the feedback-id index alone, and describes the feedback table alone', () => {
    const scans = core.filter((statement) => statement.actions.includes('dynamodb:Scan'));
    expect(scans.map((statement) => statement.actions)).toStrictEqual([['dynamodb:Scan']]);
    expect(scans.map((statement) => statement.resource).join(' ')).toContain(`/index/${FEEDBACK_ID_INDEX}`);
    const describes = core.filter((statement) => statement.actions.includes('dynamodb:DescribeTable'));
    expect(describes.map((statement) => statement.actions)).toStrictEqual([['dynamodb:DescribeTable']]);
    expect(describes.map((statement) => statement.resource).join(' ')).not.toContain('/index/');
  });

  it('names the feedback-id index as lambda/shared/indexes.py does', () => {
    expect(FEEDBACK_ID_INDEX).toBe(sourceStringConstant('FEEDBACK_BY_ID_INDEX', 'lambda', 'shared', 'indexes.py'));
  });

  it('writes voc-projects only on its partition families, the deployment\'s and one workspace id\'s', () => {
    expect(writeScopes(inline, 'Projects')).toStrictEqual([[...PROJECTS_API_PROJECT_PARTITIONS].sort(byCodeUnit)]);
    expect(actionsOn(inline, 'Projects', WRITES)).toStrictEqual(
      ['dynamodb:BatchWriteItem', 'dynamodb:DeleteItem', 'dynamodb:PutItem', 'dynamodb:UpdateItem']);
  });

  it('writes voc-jobs only on a project\'s job partitions, the deployment\'s and one workspace id\'s', () => {
    expect(writeScopes(inline, 'Jobs')).toStrictEqual([[...PROJECTS_API_JOB_PARTITIONS].sort(byCodeUnit)]);
  });

  it('builds the partitions from the families, each workspace one in one workspace id', () => {
    expect(PROJECTS_API_PROJECT_PARTITIONS).toStrictEqual([...PROJECTS_API_PROJECT_FAMILIES,
      ...PROJECTS_API_WORKSPACE_PROJECT_FAMILIES.map((family) => `WS#${ONE_WORKSPACE}#${family}`)]);
    expect(PROJECTS_API_JOB_PARTITIONS).toStrictEqual([...PROJECTS_API_JOB_FAMILIES,
      ...PROJECTS_API_WORKSPACE_JOB_FAMILIES.map((family) => `WS#${ONE_WORKSPACE}#${family}`)]);
    for (const partition of [...PROJECTS_API_PROJECT_PARTITIONS, ...PROJECTS_API_JOB_PARTITIONS]) {
      expect(partition.startsWith('WS#*')).toBe(false);
    }
  });

  it('keeps no MCP token row, other API\'s assist or other table\'s audit family in reach', () => {
    expect(PROJECTS_API_PROJECT_PARTITIONS).not.toContain('MCPGTOKEN');
    expect(PROJECTS_API_PROJECT_PARTITIONS.filter((partition) => partition.startsWith('AUDIT#')).sort(byCodeUnit))
      .toStrictEqual(['AUDIT#delete', 'AUDIT#product_context']);
    expect(PROJECTS_API_JOB_PARTITIONS.some((partition) => partition.includes('ASSIST#'))).toBe(false);
  });
});
