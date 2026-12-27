/**
 * A workspace's own erasure by email finds that workspace's board requests by their listing, never a Scan (7.506.00,
 * B4b; lambda/jobs/retention/boards.py `workspace_page`): one Query of voc-feature-requests' listing index, its
 * `WS#{one id}#FRS` partition alone, for the table's and the index's keys alone, a projection required. Each request's
 * own partition is then read on the table, by the board grants of retention-worker.ts. Held in the worker's
 * `RetentionMigrationPolicy`, which has room (its reads and walks policies are at their quota).
 */
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import { WORKSPACE_ID_PATTERN } from './core-buckets';

/** The requests' listing index (lambda/shared/indexes.py `FEATURE_REQUESTS_LISTING_INDEX`). */
const BOARD_LISTING_INDEX = 'gsi1';
/** What the walk reads of it: the keys alone (LOCKSTEP with lambda/jobs/retention/boards.py `LISTING_KEYS`). */
const BOARD_LISTING_ATTRIBUTES = ['pk', 'sk', 'gsi1pk', 'gsi1sk'];

/** The Query of one workspace's request listing (and, 8.01.00, its boards' listing), for its keys alone. */
export function workspaceBoardListingStatement(featureRequestsTable: dynamodb.ITable): iam.PolicyStatement {
  return new iam.PolicyStatement({
    sid: 'QueryWorkspaceBoardListing',
    actions: ['dynamodb:Query'],
    resources: [`${featureRequestsTable.tableArn}/index/${BOARD_LISTING_INDEX}`],
    conditions: {
      // (8.01.00, G83) and its boards' listing, `WS#{one id}#BOARDS`: a list board's audience names addresses
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [`WS#${WORKSPACE_ID_PATTERN}#FRS`, `WS#${WORKSPACE_ID_PATTERN}#BOARDS`] },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': BOARD_LISTING_ATTRIBUTES },
      StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
    },
  });
}
