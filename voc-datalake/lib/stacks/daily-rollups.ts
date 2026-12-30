/**
 * VocProcessingStack's daily rollups and the counters' workers, added together so the stack's constructor holds one
 * call for all (it is at the 400-line limit): cost per workspace (`voc-cost-rollup`, cost-rollup-worker.ts;
 * docs/multi-workspace.md "Cost per workspace"), the leadership view (`voc-adoption-rollup`, adoption-rollup-worker.ts,
 * 7.70.00; docs/leadership-view.md), and (8.00.00) the daily aggregates reconciliation (`voc-aggregates-check`) and the
 * rebuild an admin starts (`voc-aggregates-rebuild`), aggregates-check-worker.ts; docs/processing-pipeline.md. Each
 * keeps its construct id directly under the stack, so its logical ids are its own.
 */
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import type { Construct } from 'constructs';

import { grantRealtimePublish, type RealtimePublishing } from '../utils/realtime';
import { createAdoptionRollupWorker } from './adoption-rollup-worker';
import type { AdoptionRollupWorkerProps } from './adoption-rollup-worker';
import { createAggregatesCheckWorker, createAggregatesRebuildWorker } from './aggregates-check-worker';
import { createCostRollupWorker } from './cost-rollup-worker';

/** Every worker's props: the leadership view's (it reads the most tables), the cost rollup's log groups, the
 *  counters' feedback table and the Event API (a rebuild's end notice). */
export interface DailyRollupsProps extends AdoptionRollupWorkerProps {
  /** The deployment's Lambda log groups, `/aws/lambda/[<prefix>-]voc-*-<account>-<region>` (the cost rollup's). */
  lambdaLogGroupPattern: string;
  feedbackTable: dynamodb.ITable;
  realtime: RealtimePublishing;
}

export function addDailyRollups(stack: Construct, props: DailyRollupsProps): void {
  const { uniqueName, layer, kmsKey, aggregatesTable, workspacesTable, feedbackTable } = props;
  createCostRollupWorker(stack, 'CostRollupWorker', {
    uniqueName, layer, kmsKey, aggregatesTable, workspacesTable, lambdaLogGroupPattern: props.lambdaLogGroupPattern,
  });
  createAdoptionRollupWorker(stack, 'AdoptionRollupWorker', {
    uniqueName, layer, kmsKey, aggregatesTable, workspacesTable, projectsTable: props.projectsTable,
    conversationsTable: props.conversationsTable, agentsTable: props.agentsTable,
  });
  const counters = { uniqueName, layer, kmsKey, feedbackTable, aggregatesTable, workspacesTable };
  createAggregatesCheckWorker(stack, 'AggregatesCheckWorker', counters);
  // A rebuild's end reaches the admin who started it (shared/reprocess_jobs.py finish_job, docs/realtime.md).
  grantRealtimePublish(props.realtime, 'jobs', [createAggregatesRebuildWorker(stack, 'AggregatesRebuildWorker',
    { ...counters, agentsTable: props.agentsTable })]);
}
