---
item: 7.360.00
test: voc-datalake/lib/utils/audit-row-guard.test.ts::audit rows (AUDIT#*) across every stack > the pin form lookup policy may put no audit row but AUDIT#WS#* in voc-workspaces, and changes none (3h-S7)
digest: 88e7a5397f501616209bf9e323a896d862755c7a07c62b22d8002a41e72189d4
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/utils/audit-row-guard.test.ts -t '^audit rows \(AUDIT#\*\) across every stack > the pin form lookup policy may put no audit row but AUDIT#WS#\* in voc-workspaces, and changes none \(3h-S7\)$'
```

Every run below is this command with `--reporter=verbose` appended: vitest's default reporter prints no line for a
fast passing test when its output is not a terminal, and the verbose one prints each test's line; it changes nothing
of what runs. The red run is the test files' whole run on the break (the same suite, no `-t`).

## Break

The audit-row guard no longer names the lookup policy an `AUDIT#WS#*` writer: its `AUDIT_WRITERS` entry's `rolePathSuffix` made `/${PIN_FORM_LOOKUP_POLICY_ID}-none` in `lib/utils/audit-row-guard.ts`, so it matches no policy. In my scratch tree at the carry sha (d53a7e6e4, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lib/utils/audit-row-guard.ts b/voc-datalake/lib/utils/audit-row-guard.ts
index f30156e53..b7b6a828d 100644
--- a/voc-datalake/lib/utils/audit-row-guard.ts
+++ b/voc-datalake/lib/utils/audit-row-guard.ts
@@ -159,7 +159,7 @@ const AUDIT_WRITERS: readonly { readonly table: keyof AuditRowTables; readonly r
   // The projects API's pin form lookup policy (3h-S7, lib/stacks/api-projects-lambda.ts): it puts only `FORM#pf_…`
   // rows, but the role also holds the resolution policy's AUDIT#WS#* put, which a non-writer's put Deny here would
   // cancel. So it is named a writer of that partition: it carries the change and other-partition Denies only.
-  { table: 'workspacesTable', rolePathSuffix: `/${PIN_FORM_LOOKUP_POLICY_ID}`, partitionKey: 'AUDIT#WS#*' },
+  { table: 'workspacesTable', rolePathSuffix: `/${PIN_FORM_LOOKUP_POLICY_ID}-none`, partitionKey: 'AUDIT#WS#*' },
   // A workspace's hard delete (lib/stacks/workspace-delete-worker.ts): one tombstone per deleted item and memory
   // (AUDIT#tombstone#<source>, AUDIT#tombstone#memory: a conditional put of a new key, shared/ws_repo.py
   // WorkspaceTombstones), and the platform's completed row (AUDIT#workspace-deletes).
```

## Red

The test files run on this break (3 of 253 red, this one among them); its failure, at its own expectation:

```
 FAIL  lib/utils/audit-row-guard.test.ts > audit rows (AUDIT#*) across every stack > the pin form lookup policy may put no audit row but AUDIT#WS#* in voc-workspaces, and changes none (3h-S7)
AssertionError: expected [] to strictly equal [ { …(2) } ]

- Expected
+ Received

- [
-   {
-     "condition": {
-       "ForAnyValue:StringLike": {
-         "dynamodb:LeadingKeys": [
-           "AUDIT#*",
-           "WS#ws_??????????????????????????#AUDIT#*",
-         ],
-       },
-       "ForAnyValue:StringNotLike": {
-         "dynamodb:LeadingKeys": [
-           "AUDIT#WS#*",
-         ],
-       },
-     },
-     "tables": [
-       "WorkspacesTable",
-     ],
-   },
- ]
+ []

 ❯ lib/utils/audit-row-guard.test.ts:224:64
    222|
    223|   it('the pin form lookup policy may put no audit row but AUDIT#WS#* i…
    224|     expect(partitionLimits('VocApiStack/PinFormLookupPolicy')).toStric…
       |                                                                ^
    225|       { tables: ['WorkspacesTable'], condition: { ...AUDIT_CONDITION,
    226|         'ForAnyValue:StringNotLike': { 'dynamodb:LeadingKeys': ['AUDIT…


 Test Files  1 failed | 2 passed (3)
      Tests  3 failed | 250 passed (253)
```

## Green

Three runs of the command above after restoring the file (byte-equal), one at a time (Node 22.23.4 on this machine's
PATH; the engines pin asks for 24, which only the session's shim provides).

```
 ✓ lib/utils/audit-row-guard.test.ts > audit rows (AUDIT#*) across every stack > the pin form lookup policy may put no audit row but AUDIT#WS#* in voc-workspaces, and changes none (3h-S7) 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 104 skipped (105)
```

```
 ✓ lib/utils/audit-row-guard.test.ts > audit rows (AUDIT#*) across every stack > the pin form lookup policy may put no audit row but AUDIT#WS#* in voc-workspaces, and changes none (3h-S7) 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 104 skipped (105)
```

```
 ✓ lib/utils/audit-row-guard.test.ts > audit rows (AUDIT#*) across every stack > the pin form lookup policy may put no audit row but AUDIT#WS#* in voc-workspaces, and changes none (3h-S7) 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 104 skipped (105)
```

## Reasons

Over the synthesized app, the test asserts that the guard puts on the lookup policy the Denies of an `AUDIT#WS#*` writer: no audit row in any other partition and no change to one. Then a put Deny on it does not cancel the resolution policy's own audit put on the same role. Red on this break: the guard no longer recognises the policy as that writer, so it carries the wrong Denies. (Plumbing: nothing runs with RESOLVE off.)
