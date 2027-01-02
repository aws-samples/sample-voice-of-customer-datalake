/**
 * The erased addresses' record in voc-aggregates (8.00.00, review retention-04 residual;
 * lambda/shared/erased_addresses.py): put by voc-retention alone (the table's audit writer), read by the agent
 * conductor before a plan write step runs (lambda/agents/conductor/plan_erasure.py).
 *
 * LOCKSTEP with lambda/shared/erased_addresses.py `PK_PREFIX` and `FIELDS` (erased-addresses.test.ts reads it).
 */

/** Every address's partition, `AUDIT#erased_address#{address hash}`, for a `dynamodb:LeadingKeys` condition. */
export const ERASED_ADDRESS_PARTITIONS = 'AUDIT#erased_address#*';

/** The attributes the conductor's Query reads: the key and the record's own fields. */
export const ERASED_ADDRESS_ATTRIBUTES = ['pk', 'sk', 'run_id', 'event', 'at', 'workspace_id'] as const;
