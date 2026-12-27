/**
 * voc-retention's code bundle and handler (lambda/jobs/retention/handler.py), out of retention-worker.ts (its size):
 * staged from `lambda/`, pruned to `jobs/retention`, `shared/` and the engineering files the erasure imports
 * (retention-worker.ts `RETENTION_ENGINEERING_FILES`, which stays there: lambda/jobs/retention/test/
 * test_engineering_erasure.py reads it from that file). The worker's Lambda takes both (retention-worker.ts
 * `createRetentionWorker`); nothing here creates a construct.
 */
import * as lambda from 'aws-cdk-lib/aws-lambda';
import { PY_LAMBDA_ASSET_EXCLUDES, WORKER_TREE_ASSET_EXCLUDES } from '../utils/lambda-asset-excludes';
import { pythonLambdaAsset } from '../utils/python-lambda-asset';

/** Path-style handler: the bundle keeps `jobs/retention/` with `shared/` beside `jobs/`. */
export const RETENTION_HANDLER = 'jobs/retention/handler.lambda_handler';

/**
 * The bundle's own excludes, after the shared ones: `jobs/retention`, `jobs/__init__.py`, `shared/` and, of the
 * engineering tree the worker trees' list leaves out, only `RETENTION_ENGINEERING_FILES` (7.84.00: its folder taken
 * back in, then everything in it but those), so no other job, API handler or worker tree moves this hash.
 */
export const RETENTION_OWN_EXCLUDES = [
  '/aggregator/', '/api/', '/processor/', '/research/',
  '/jobs/*', '!/jobs/__init__.py', '!/jobs/retention/',
  '!/engineering/', '/engineering/*', '!/engineering/__init__.py', '!/engineering/rows.py',
  '!/engineering/agent_memory/', '/engineering/agent_memory/*', '!/engineering/agent_memory/__init__.py',
  '!/engineering/agent_memory/erasure.py',
];

/** Staged from `lambda/`, pruned by the shared excludes and `RETENTION_OWN_EXCLUDES`; `engineeringFiles` copied in
 *  (retention-worker.ts `RETENTION_ENGINEERING_FILES`). */
export function retentionCode(engineeringFiles: readonly string[]): lambda.Code {
  return pythonLambdaAsset('lambda', {
    exclude: [...PY_LAMBDA_ASSET_EXCLUDES, ...WORKER_TREE_ASSET_EXCLUDES, ...RETENTION_OWN_EXCLUDES],
    copy: [
      'mkdir -p /asset-output/jobs /asset-output/engineering/agent_memory',
      'cp /asset-input/jobs/__init__.py /asset-output/jobs/',
      'cp -r /asset-input/jobs/retention /asset-output/jobs/',
      'cp -r /asset-input/shared /asset-output/',
      ...engineeringFiles.map((file) => `cp /asset-input/${file} /asset-output/${file}`),
    ],
  });
}
