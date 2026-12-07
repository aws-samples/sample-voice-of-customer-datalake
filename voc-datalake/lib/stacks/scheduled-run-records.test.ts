/**
 * The scheduled jobs that record their deployment runs for the migration (lambda/shared/scheduled_runs.py, 3h-M1
 * item 6; docs/multi-workspace.md "Quiescence"): each one's role holds `grantScheduledRunRecord`'s one statement, a
 * PutItem on voc-aggregates' `MIGRATION#job_runs` held to a run row's fields, and writes nothing of voc-workspaces.
 */
import { beforeAll, describe, expect, it } from 'vitest';
import type { Template } from 'aws-cdk-lib/assertions';

import { SCHEDULED_RUN_RECORD_CONDITION } from '../test-support/scheduled-run-statements';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { findWorkerFunction, pinnedStatements } from '../test-support/worker-function';
import { SCHEDULED_RUNS_PARTITION } from '../utils/scheduled-run-grant';

const holder: { processing?: Template } = {};
const processing = (): Template => holder.processing ?? (holder.processing = synthProcessingTemplate());

beforeAll(() => {
  processing();
}, SYNTH_TIMEOUT_MS);

/** The role of the function whose name starts `functionName` (lib/utils/naming.ts `uniqueName`): its one statement
 *  naming the runs' partition is the run row's put on voc-aggregates, its function is told voc-aggregates, and it
 *  writes nothing of voc-workspaces. */
function expectRunRecord(functionName: string): void {
  const fn = findWorkerFunction(processing(), functionName);
  const statements = pinnedStatements(processing(), fn.Role['Fn::GetAtt'][0]);
  const records = statements.filter((statement) => JSON.stringify(statement.condition ?? {}).includes(SCHEDULED_RUNS_PARTITION));
  expect(records.map((statement) => ({ actions: statement.actions, condition: statement.condition })))
    .toStrictEqual([{ actions: ['dynamodb:PutItem'], condition: SCHEDULED_RUN_RECORD_CONDITION }]);
  expect(records[0]?.resource).toMatch(/Aggregates/);
  expect(JSON.stringify(fn.Environment.Variables.AGGREGATES_TABLE)).toMatch(/Aggregates/);
  const workspacesWrites = statements.filter((statement) => /Workspaces/.test(statement.resource)
    && statement.actions.some((action) => /Put|Update|Delete|Write/.test(action)));
  expect(workspacesWrites).toStrictEqual([]);
}

// Literal titles, so the roadmap gate can register each (its resolver reads string literals, not it.each's). Each is
// a job of lambda/shared/scheduled_runs.py `RECORDED_JOBS`.
describe('VocProcessingStack: the scheduled jobs record their deployment runs', () => {
  it('names the partition the Python helper writes (LOCKSTEP with scheduled_runs.py RUNS_PARTITION)', () => {
    expect(SCHEDULED_RUNS_PARTITION).toBe('MIGRATION#job_runs');
    expect(SCHEDULED_RUN_RECORD_CONDITION['ForAllValues:StringLike']['dynamodb:LeadingKeys'])
      .toStrictEqual([SCHEDULED_RUNS_PARTITION]);
  });

  it('briefing_dispatch puts its run row in voc-aggregates, and writes nothing of voc-workspaces', () => {
    expectRunRecord('voc-briefing-');
  });

  it('memory_scanner puts its run row in voc-aggregates, and writes nothing of voc-workspaces', () => {
    expectRunRecord('voc-memory-scanner-');
  });

  it('memory_retention puts its run row in voc-aggregates, and writes nothing of voc-workspaces', () => {
    expectRunRecord('voc-memory-retention-');
  });

  it('agent_heartbeat puts its run row in voc-aggregates, and writes nothing of voc-workspaces', () => {
    expectRunRecord('voc-agent-heartbeat-');
  });

  it('cost_rollup puts its run row in voc-aggregates, and writes nothing of voc-workspaces', () => {
    expectRunRecord('voc-cost-rollup-');
  });

  it('adoption_rollup puts its run row in voc-aggregates, and writes nothing of voc-workspaces', () => {
    expectRunRecord('voc-adoption-rollup-');
  });
});
