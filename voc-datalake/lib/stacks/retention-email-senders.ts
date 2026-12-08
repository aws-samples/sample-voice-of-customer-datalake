/**
 * @fileoverview The partitions where the retention worker's erasure by email deletes the email inbox's per-sender
 * counter rows (TENETS.md D5's row of 7.447.00, fixed). The deletes themselves are granted in the worker's role's
 * own inline policy (retention-worker.ts), as every table delete of that role is.
 */
import { WORKSPACE_ID_PATTERN } from './core-buckets';

/**
 * The email inbox's per-sender counter rows in voc-watermarks (lambda/shared/email_intake_keys.py `sender_row_key`:
 * the deployment's `email_intake#sender#<hash>#<day>` and one workspace id's `WS#{ws}#email_intake#sender#…`, the
 * migrating default's copies among them): an erasure by email deletes the address's rows of the last days there, one
 * DeleteItem by exact key each (lambda/jobs/retention/email_senders.py), no GetItem, Query or Scan of the table (the
 * DeleteItem returns the deleted row, `ALL_OLD`, only to count it). The delete is the worker's only grant on
 * voc-watermarks. IAM cannot tell one sender's row from another's (the hash is the key's middle): the pattern reaches
 * every sender's row, `domain:` buckets included (TENETS.md tenet 6's gaps); the code deletes the erased address's
 * keys only, never a `domain:` bucket's.
 */
export const EMAIL_SENDER_PARTITIONS = ['email_intake#sender#*', `WS#${WORKSPACE_ID_PATTERN}#email_intake#sender#*`];
/**
 * A workspace's watermark directory in voc-aggregates (lambda/shared/ws_repo.py `watermark_directory_key`,
 * `WS#{ws}#WATERMARK_KEYS`), one workspace id: the same erasure deletes each sender row's directory row there by its
 * exact key. IAM cannot pin the sort key: the delete reaches every directory row of a workspace (every plugin's
 * watermarks are listed there, and a wrong delete would hide a live watermark from the workspace's hard delete:
 * TENETS.md tenet 6's gaps); the code deletes only `email_intake#sender#…` sort keys of the erased address.
 */
export const WATERMARK_DIRECTORY_PARTITIONS = [`WS#${WORKSPACE_ID_PATTERN}#WATERMARK_KEYS`];
