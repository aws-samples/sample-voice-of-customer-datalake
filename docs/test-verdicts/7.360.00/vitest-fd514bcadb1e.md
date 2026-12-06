---
item: 7.360.00
test: voc-datalake/lib/customer-data-deletes.test.ts::customer-data, workspace and audit deletes across every stack > voc-workspaces: only the workspaces and users APIs, the domain APIs' resolution and voc-retention write, each in its partitions
digest: 1ebc5ae11d2fde1f1cb7d1ae43c298170d94a2f36d54ac0c8aa97766726a2de4
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 93eddc019eb3b5179905b27654f821126bf0c583
tree: 1bc27940d7beb3d6dd85c7f3e75e6fc4b8fba003
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The projects API may claim a workspace prototype's pin form lookup row (3h-S7, the owner's option 1, decided as recommended while the owner slept): a customer-managed PinFormLookupPolicy on ProjectsLambdaRole with a key-scoped PutItem and a GetItem on voc-workspaces' FORM#pf_ plus 16 ?, on the table's ARN, and no delete; the audit-row guard names it an AUDIT#WS#* writer; WORKSPACE_WRITERS lists it; the stack's resource headroom goes 75 to 74. No behaviour change with RESOLVE off.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/customer-data-deletes.test.ts -t '^customer-data, workspace and audit deletes across every stack > voc-workspaces: only the workspaces and users APIs, the domain APIs'"'"' resolution and voc-retention write, each in its partitions$'
```

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run changes).

## Break

The lookup grant's key widened to every form's lookup row: `PIN_FORM_LOOKUP_PARTITION` `FORM#pf_????????????????` made `FORM#*` in `lib/utils/workspace-resolution-grants.ts` (a feedback form's `FORM#ff_` rows included). In my scratch tree at the carry sha (d53a7e6e4, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lib/utils/workspace-resolution-grants.ts b/voc-datalake/lib/utils/workspace-resolution-grants.ts
index 00c4e5a3f..98db37e35 100644
--- a/voc-datalake/lib/utils/workspace-resolution-grants.ts
+++ b/voc-datalake/lib/utils/workspace-resolution-grants.ts
@@ -32,7 +32,7 @@ export const WORKSPACE_AUDIT_PARTITION = 'AUDIT#WS#*';
 export const WORKSPACE_RESOLUTION_POLICY_ID = 'WorkspaceResolutionPolicy';
 /** A workspace prototype's pin form lookup row in voc-workspaces (lambda/shared/workspace_routing.py `hold_lookup`,
  *  3h-S7): `FORM#pf_<16 hex>` / `META`, so never a feedback form's `FORM#ff_…` row. */
-export const PIN_FORM_LOOKUP_PARTITION = 'FORM#pf_????????????????';
+export const PIN_FORM_LOOKUP_PARTITION = 'FORM#*';
 /** The attributes its put writes (lambda/shared/workspace_routing.py `claim_lookup`: the key, `workspace_id` and
  *  `created_at`), so a put IAM allows over an existing row can carry nothing but routing fields. */
 export const PIN_FORM_LOOKUP_ATTRIBUTES = ['pk', 'sk', 'workspace_id', 'created_at'] as const;
```

## Red

The recorded break replayed on this tree:

```
 × lib/customer-data-deletes.test.ts > customer-data, workspace and audit deletes across every stack > voc-workspaces: only the workspaces and users APIs, the domain APIs' resolution and voc-retention write, each in its partitions 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 40 skipped (41)
 FAIL  lib/customer-data-deletes.test.ts > customer-data, workspace and audit deletes across every stack > voc-workspaces: only the workspaces and users APIs, the domain APIs' resolution and voc-retention write, each in its partitions
AssertionError: expected { …(9) } to strictly equal { …(9) }
- Expected
+ Received
```

## Green

Three runs after restoring (byte-equal), one at a time.

```
 ✓ lib/customer-data-deletes.test.ts > customer-data, workspace and audit deletes across every stack > voc-workspaces: only the workspaces and users APIs, the domain APIs' resolution and voc-retention write, each in its partitions 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 40 skipped (41)
```

```
 ✓ lib/customer-data-deletes.test.ts > customer-data, workspace and audit deletes across every stack > voc-workspaces: only the workspaces and users APIs, the domain APIs' resolution and voc-retention write, each in its partitions 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 40 skipped (41)
```

```
 ✓ lib/customer-data-deletes.test.ts > customer-data, workspace and audit deletes across every stack > voc-workspaces: only the workspaces and users APIs, the domain APIs' resolution and voc-retention write, each in its partitions 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 40 skipped (41)
```

## Reasons

Over every synthesized stack, the test lists each role and policy that writes voc-workspaces with the partitions it may write (`WORKSPACE_WRITERS`), and asserts the synthesized grants are exactly those. Since this release the lookup policy's entry is `FORM#pf_` plus 16 `?`. Red on this break: the policy writes `FORM#*`, every form's lookup row, a feedback form's included, which the list does not allow. (Plumbing: nothing runs with RESOLVE off.)
- **Re-recorded** by voc-eval3/1: Re-recorded at train 11's frozen 1454d1a9e (its carries moved this test's digest and the code the recorded break changed): the break remade on today's code (the same change to the same line), red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 13's frozen 93eddc019 (its carries edited this test's file and moved its digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
