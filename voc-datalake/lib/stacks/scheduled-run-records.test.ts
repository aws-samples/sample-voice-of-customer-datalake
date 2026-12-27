/**
 * The scheduled jobs that record their deployment runs for the migration (lambda/shared/scheduled_runs.py, 3h-M1
 * item 6; docs/multi-workspace.md "Quiescence"): each one's role holds `grantScheduledRunRecord`'s one statement, a
 * PutItem on voc-aggregates' rows of its OWN job's partition, `MIGRATION#job_runs#<job>` (8.00.00), held to a run row's
 * fields, and writes nothing of voc-workspaces.
 */
import { beforeAll, describe, expect, it } from 'vitest';
import type { Template } from 'aws-cdk-lib/assertions';

import { scheduledRunRecordCondition } from '../test-support/scheduled-run-statements';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { findWorkerFunction, pinnedStatements } from '../test-support/worker-function';
import { SCHEDULED_RUNS_PARTITION_PREFIX, scheduledRunsPartition, type ScheduledJob } from '../utils/scheduled-run-grant';

const holder: { processing?: Template } = {};
const processing = (): Template => holder.processing ?? (holder.processing = synthProcessingTemplate());

beforeAll(() => {
  processing();
}, SYNTH_TIMEOUT_MS);

/** The role of the function whose name starts `functionName` (lib/utils/naming.ts `uniqueName`): its one statement
 *  naming a runs' partition is the run row's put on voc-aggregates in `job`'s own partition (never the shared one of
 *  before 8.00.00, nor another job's), its function is told voc-aggregates, and it writes nothing of voc-workspaces. */
function expectRunRecord(functionName: string, job: ScheduledJob): void {
  const fn = findWorkerFunction(processing(), functionName);
  const statements = pinnedStatements(processing(), fn.Role['Fn::GetAtt'][0]);
  const records = statements.filter((statement) => JSON.stringify(statement.condition ?? {}).includes('MIGRATION#job_runs'));
  expect(records.map((statement) => ({ actions: statement.actions, condition: statement.condition })))
    .toStrictEqual([{ actions: ['dynamodb:PutItem'], condition: scheduledRunRecordCondition(job) }]);
  expect(records[0]?.resource).toMatch(/Aggregates/);
  expect(JSON.stringify(fn.Environment.Variables.AGGREGATES_TABLE)).toMatch(/Aggregates/);
  const workspacesWrites = statements.filter((statement) => /Workspaces/.test(statement.resource)
    && statement.actions.some((action) => /Put|Update|Delete|Write/.test(action)));
  expect(workspacesWrites).toStrictEqual([]);
}

// One test per job, each with its own title. Each is a job of lambda/shared/scheduled_runs.py `RECORDED_JOBS`.
describe('VocProcessingStack: the scheduled jobs record their deployment runs', () => {
  it('names each job\'s own partition as the Python helper writes it (LOCKSTEP with scheduled_runs.py runs_partition)', () => {
    expect(SCHEDULED_RUNS_PARTITION_PREFIX).toBe('MIGRATION#job_runs#');
    expect(scheduledRunsPartition('briefing_dispatch')).toBe('MIGRATION#job_runs#briefing_dispatch');
    expect(scheduledRunRecordCondition('radar_scan')['ForAllValues:StringLike']['dynamodb:LeadingKeys'])
      .toStrictEqual([scheduledRunsPartition('radar_scan')]);
  });

  it('briefing_dispatch puts its run row in voc-aggregates, and writes nothing of voc-workspaces', () => {
    expectRunRecord('voc-briefing-', 'briefing_dispatch');
  });

  it('memory_scanner puts its run row in voc-aggregates, and writes nothing of voc-workspaces', () => {
    expectRunRecord('voc-memory-scanner-', 'memory_scanner');
  });

  it('memory_retention puts its run row in voc-aggregates, and writes nothing of voc-workspaces', () => {
    expectRunRecord('voc-memory-retention-', 'memory_retention');
  });

  it('agent_heartbeat puts its run row in voc-aggregates, and writes nothing of voc-workspaces', () => {
    expectRunRecord('voc-agent-heartbeat-', 'agent_heartbeat');
  });

  it('cost_rollup puts its run row in voc-aggregates, and writes nothing of voc-workspaces', () => {
    expectRunRecord('voc-cost-rollup-', 'cost_rollup');
  });

  it('adoption_rollup puts its run row in voc-aggregates, and writes nothing of voc-workspaces', () => {
    expectRunRecord('voc-adoption-rollup-', 'adoption_rollup');
  });
});
