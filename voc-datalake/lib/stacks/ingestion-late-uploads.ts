/**
 * A late upload's hand-off (8.01.00, G108; docs/multi-workspace.md "Export and delete", step 4): an S3-triggered
 * ingestor that refuses a file in a workspace whose hard delete has begun, or that is gone, invokes the workspace's
 * delete, `voc-workspace-delete` (VocProcessingStack, workspace-delete-worker.ts), by name (Processing deploys after
 * this stack), with `{workspace_id, late_uploads}` only (plugins/_shared/late_uploads.py). The delete sweeps the
 * workspace's `ws/{ws}/` of the import bucket again (lambda/jobs/workspace_delete/late_uploads.py): its own grants
 * already reach that prefix (the `importObjects` grant), so the ingestor's role gains only the invoke, and still no
 * delete of anything.
 *
 * Built only with the hard delete (lib/utils/workspace-hard-delete.ts): without it, no invoke and no `DELETE_FUNCTION`,
 * and the ingestor hands nothing. Each plugin's ingestor has a role of its own (ingestion-roles.ts `roleFor`), so the
 * invoke reaches only a plugin with an S3 trigger. Pay per use: one invoke per refused notification, no fixed cost.
 */
import type * as cdk from 'aws-cdk-lib';
import type * as lambda from 'aws-cdk-lib/aws-lambda';

import { WORKSPACE_DELETE_FUNCTION_BASE_NAME } from '../utils/function-names';
import { grantInvokeByName } from '../utils/worker-lambda';
import { workspaceHardDeleteEnabled } from '../utils/workspace-hard-delete';

/** The env var naming the delete job on an S3-triggered ingestor (plugins/_shared/late_uploads.py DELETE_FUNCTION). */
export const LATE_UPLOAD_DELETE_ENV = 'DELETE_FUNCTION';
/** The invoke statement's sid. */
export const LATE_UPLOAD_HAND_OFF_SID = 'HandLateUploadsToWorkspaceDelete';

/** Let `fn`, an S3-triggered ingestor, hand a late upload to the workspace's delete (with the hard delete only). */
export function grantLateUploadHandOff(stack: cdk.Stack, fn: lambda.Function,
  uniqueName: (baseName: string) => string): void {
  if (!workspaceHardDeleteEnabled(stack)) return;
  const role = fn.role;
  if (role === undefined) throw new Error('an S3-triggered ingestor has no role');
  const name = uniqueName(WORKSPACE_DELETE_FUNCTION_BASE_NAME);
  grantInvokeByName(stack, role, [name], LATE_UPLOAD_HAND_OFF_SID);
  fn.addEnvironment(LATE_UPLOAD_DELETE_ENV, name);
}
