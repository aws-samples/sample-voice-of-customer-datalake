/**
 * (8.00.00, G249 and G251) The coach's benchmark step's grants on the runtime's role (lambda/engineering/runtime/
 * benchmark_run.py, the `benchmark` action a coach's proposal hands on; kept apart so engineering-runtime.ts stays
 * within its size):
 * - the session's request written once under the run's `_bench/` keys (`PutObject`, create-only: the bucket refuses a
 *   put without If-None-Match);
 * - the session's scorecards read under its own agent keys (`GetObject`, no listing: one never written answers 403,
 *   read as missing);
 * - a connection's own benchmark cases read (`GetItem`, `Query` on `WS#<ws>#BENCH#*` alone).
 * The session itself is an agent role's, narrowed by its session policy to Bedrock and the run's objects
 * (runtime/launcher.py `bench_for`: the role's own grants already read the run's keys and write its own); the verdict
 * is the skills store's `record_benchmark`, written by voc-engineering-proposals (stream A4, op `benchmark`:
 * engineering-proposals.ts `ProposalSkillBenchmark`, `ProposalSkillHistory`), since this role only reads a skill's rows
 * (`LearningCoachSkills`) and may put no history row (the audit-row guard); it reads the record back there. No delete,
 * no fixed cost: a session runs only for a coach's proposal, and ends with it.
 */
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as s3 from 'aws-cdk-lib/aws-s3';

import { engineeringKeysOf } from './core-buckets';
import { grantEngineeringObjects } from './engineering-object-grants';

export function grantBenchmark(role: iam.Role, engineeringTable: dynamodb.ITable, workspaceBucket: s3.IBucket): void {
  grantEngineeringObjects(role, workspaceBucket, [
    { sid: 'BenchmarkRequests', action: 's3:PutObject', keys: (keys) => keys.benchRequests },
    { sid: 'BenchmarkResults', action: 's3:GetObject', keys: (keys) => keys.benchResults },
  ], 'A benchmark\'s request under any run\'s _bench/ keys (create-only writes) and its session\'s scorecards under that session\'s _bench/ keys (read only): known only at run time');
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'BenchmarkCaseReads', actions: ['dynamodb:GetItem', 'dynamodb:Query'], resources: [engineeringTable.tableArn],
    conditions: {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': engineeringKeysOf(role, (keys) => keys.benchPartitions) },
      Null: { 'dynamodb:LeadingKeys': 'false' },
    },
  }));
}
