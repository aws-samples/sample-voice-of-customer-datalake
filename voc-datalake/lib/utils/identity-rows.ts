/**
 * (8.00.00, G64) Which accounts an address named, kept for an erasure by email: one row per account in voc-aggregates,
 * `IDENTITY#{sha256 of the address}` / `{sub}` (lambda/shared/identity_rows.py `IDENTITY_PREFIX`). The users API puts
 * them (an account's create, before its delete) and Queries them back for an erasure's accounts
 * (lambda/shared/erasure_accounts.py); voc-retention deletes them once the erasure's accounts phase ran
 * (lambda/jobs/retention/accounts.py). Each grant on them is pinned to these partitions by `dynamodb:LeadingKeys`.
 */
export const IDENTITY_PARTITIONS: readonly string[] = ['IDENTITY#*'];
