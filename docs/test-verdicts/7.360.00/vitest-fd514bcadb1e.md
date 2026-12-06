---
item: 7.360.00
test: voc-datalake/lib/customer-data-deletes.test.ts::customer-data, workspace and audit deletes across every stack > voc-workspaces: only the workspaces and users APIs, the domain APIs' resolution and voc-retention write, each in its partitions
digest: 733c7882a3157a9d96b5984402074e2304ccb12b09923f142743d030d5e97ea0
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: d53a7e6e4b7c8f6ae8d7067422b56c480b34231c
tree: cc35160879bad4b2a50d9ba8cf61feb65ad8fd63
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

Every run below is this command with `--reporter=verbose` appended: vitest's default reporter prints no line for a
fast passing test when its output is not a terminal, and the verbose one prints each test's line; it changes nothing
of what runs. The red run is the test files' whole run on the break (the same suite, no `-t`).

## Break

The lookup grant's key widened to every form's lookup row: `PIN_FORM_LOOKUP_PARTITION` `FORM#pf_????????????????` made `FORM#*` in `lib/utils/workspace-resolution-grants.ts` (a feedback form's `FORM#ff_` rows included). In my scratch tree at the carry sha (d53a7e6e4, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lib/utils/workspace-resolution-grants.ts b/voc-datalake/lib/utils/workspace-resolution-grants.ts
index 8ec3f5288..6348cbc98 100644
--- a/voc-datalake/lib/utils/workspace-resolution-grants.ts
+++ b/voc-datalake/lib/utils/workspace-resolution-grants.ts
@@ -32,7 +32,7 @@ export const WORKSPACE_AUDIT_PARTITION = 'AUDIT#WS#*';
 export const WORKSPACE_RESOLUTION_POLICY_ID = 'WorkspaceResolutionPolicy';
 /** A workspace prototype's pin form lookup row in voc-workspaces (lambda/shared/workspace_routing.py `hold_lookup`,
  *  3h-S7): `FORM#pf_<16 hex>` / `META`, so never a feedback form's `FORM#ff_…` row. */
-export const PIN_FORM_LOOKUP_PARTITION = 'FORM#pf_????????????????';
+export const PIN_FORM_LOOKUP_PARTITION = 'FORM#*';
 /** The projects API's policy that claims it (lib/stacks/api-projects-lambda.ts), a writer of `AUDIT#WS#*` to the
  *  audit-row guard (lib/utils/audit-row-guard.ts). */
 export const PIN_FORM_LOOKUP_POLICY_ID = 'PinFormLookupPolicy';
```

## Red

The test files run on this break (2 of 253 red, this one among them); its failure, at its own expectation:

```
 FAIL  lib/customer-data-deletes.test.ts > customer-data, workspace and audit deletes across every stack > voc-workspaces: only the workspaces and users APIs, the domain APIs' resolution and voc-retention write, each in its partitions
AssertionError: expected { …(9) } to strictly equal { …(9) }

- Expected
+ Received

@@ -1,11 +1,11 @@
  {
    "VocApiStack/FeedbackFormLambdaRole": [
      "FORM#*",
    ],
    "VocApiStack/PinFormLookupPolicy": [
-     "FORM#pf_????????????????",
+     "FORM#*",
    ],
    "VocApiStack/UsersLambdaRole": [
      "AUDIT#WS#*",
      "USER#*",
      "WS#*",

 ❯ lib/customer-data-deletes.test.ts:475:21
    473|       writers[grant.role] = unionOf(writers[grant.role] ?? [], scopeOf…
    474|     }
    475|     expect(writers).toStrictEqual(WORKSPACE_WRITERS);
       |                     ^
    476|   });
    477|


 Test Files  2 failed | 1 passed (3)
      Tests  2 failed | 251 passed (253)
```

## Green

Three runs of the command above after restoring the file (byte-equal), one at a time (Node 22.23.4 on this machine's
PATH; the engines pin asks for 24, which only the session's shim provides).

```
 ✓ lib/customer-data-deletes.test.ts > customer-data, workspace and audit deletes across every stack > voc-workspaces: only the workspaces and users APIs, the domain APIs' resolution and voc-retention write, each in its partitions 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 40 skipped (41)
```

```
 ✓ lib/customer-data-deletes.test.ts > customer-data, workspace and audit deletes across every stack > voc-workspaces: only the workspaces and users APIs, the domain APIs' resolution and voc-retention write, each in its partitions 4ms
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
