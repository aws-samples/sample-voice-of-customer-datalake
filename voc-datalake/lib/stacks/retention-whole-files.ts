/**
 * voc-retention's grants for the whole-file originals (8.00.00; TENETS.md D5; docs/source-policies.md#whole-files):
 *
 * - G91: an erasure by a value rewrites a whole file it reaches without the erased records
 *   (lambda/jobs/retention/file_rewrite.py): it reads the file (GetObject, which HeadObject needs too) and puts the new
 *   version and its work copy beside it, `If-None-Match` always (the raw bucket's write-once rule,
 *   core-buckets.ts `DenyRawWritesWithoutIfNoneMatch`, binds these puts too); the old versions go with the deletes the
 *   worker holds already on `raw/*` and a workspace's `ws/{one id}/raw/*`.
 * - G92: a whole-source erasure reads the head of each CSV / JSON upload of its scope (the source it names) to delete
 *   those no item points at (lambda/jobs/retention/orphan_uploads.py); the listing is the worker's `raw/*` one.
 *
 * The places: the whole-file folders below the deployment's `raw/` and one workspace id's `ws/{id}/raw/`
 * (`WHOLE_FILE_FOLDERS`; never `ws/*`), and the deployment's S3 import originals; never a workspace's (the worker may not
 * delete them, `DenyWorkspaceImportOriginalDeletes`: since 8.00.00 it rewrites one through its rewrite role alone,
 * retention-import-rewrite.ts). `manual_import/` holds a paste's file
 * beside the pasted reviews' per-item archives, which the read reaches too (only the code picks the paste's file). The
 * read in the listings policy (reads only), the put in the role's inline policy with the worker's other writes.
 */
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as s3 from 'aws-cdk-lib/aws-s3';

import { acknowledgeNag, resourceFinding } from '../utils/nag-ack';
import { grantObjectWrite } from './retention-object-writes';
import { RAW_LAYER_PREFIX, WORKSPACE_RAW_LAYER_PREFIX } from './core-buckets';

/** The whole-file folders below either scope's raw root (LOCKSTEP: lambda/shared/retention.py `_WHOLE_UPLOAD_FOLDERS`,
 *  and the paste confirm's `manual_import/`). */
const WHOLE_FILE_FOLDERS = ['csv_upload/', 'json_upload/', 'feedback_form/import/', 'manual_import/'] as const;
/** The deployment's S3 import originals (plugins/_shared/raw_original.py). */
const DEPLOYMENT_IMPORT_ORIGINALS = `${RAW_LAYER_PREFIX}s3_import/`;

/** Every place a whole file the worker may rewrite is under (the module docstring). */
function wholeFilePlaces(): string[] {
  return [
    ...WHOLE_FILE_FOLDERS.map((folder) => `${RAW_LAYER_PREFIX}${folder}`),
    DEPLOYMENT_IMPORT_ORIGINALS,
    ...WHOLE_FILE_FOLDERS.map((folder) => `${WORKSPACE_RAW_LAYER_PREFIX}${folder}`),
  ];
}

/** The read (listings policy) and the put (inline). */
export function grantWholeFileRewrites(role: iam.Role, listings: iam.ManagedPolicy, bucket: s3.IBucket): void {
  const objects = wholeFilePlaces().map((place) => bucket.arnForObjects(`${place}*`));
  listings.addStatements(new iam.PolicyStatement({ sid: 'ReadWholeFiles', actions: ['s3:GetObject'],
    resources: objects }));
  // (No sid: the inline policy's margin under CDK's split, as the quarantine's delete.)
  grantObjectWrite(role, new iam.PolicyStatement({ actions: ['s3:PutObject'], resources: objects }));
  const reason = 'An erasure rewrites a whole-file original it reaches without the erased records (a new version, '
    + 'If-None-Match): the whole-file folders of the deployment\'s raw/ and one workspace id\'s, never another prefix';
  acknowledgeNag(role, [{ id: 'AwsSolutions-IAM5', reason, findings: objects.map(resourceFinding) }]);
  acknowledgeNag(listings, [{ id: 'AwsSolutions-IAM5', reason, findings: objects.map(resourceFinding) }]);
}
