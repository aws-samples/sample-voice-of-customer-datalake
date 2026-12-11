---
item: 7.360.00
test: voc-datalake/lib/utils/audit-row-guard.test.ts::audit rows (AUDIT#*) across every stack > the pin form lookup policy may put no audit row but AUDIT#WS#* in voc-workspaces, and changes none (3h-S7)
digest: afa4c45f409609107a8d1b96496fd75a35527932b4498d0d95ca036e94d15a1a
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run changes).

## Break

The audit-row guard no longer names the lookup policy an `AUDIT#WS#*` writer: its `AUDIT_WRITERS` entry's `rolePathSuffix` made `/${PIN_FORM_LOOKUP_POLICY_ID}-none` in `lib/utils/audit-row-guard.ts`, so it matches no policy. In my scratch tree at the carry sha (d53a7e6e4, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lib/utils/audit-row-guard.ts b/voc-datalake/lib/utils/audit-row-guard.ts
--- a/voc-datalake/lib/utils/audit-row-guard.ts
+++ b/voc-datalake/lib/utils/audit-row-guard.ts
@@ -159,7 +159,7 @@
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

The recorded break replayed on this tree:

```
 × lib/utils/audit-row-guard.test.ts > audit rows (AUDIT#*) across every stack > the pin form lookup policy may put no audit row but AUDIT#WS#* in voc-workspaces, and changes none (3h-S7) 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 110 skipped (111)
 FAIL  lib/utils/audit-row-guard.test.ts > audit rows (AUDIT#*) across every stack > the pin form lookup policy may put no audit row but AUDIT#WS#* in voc-workspaces, and changes none (3h-S7)
AssertionError: expected [] to strictly equal [ { …(2) } ]
- Expected
+ Received
```

## Green

Three runs after restoring (byte-equal), one at a time.

```
 ✓ lib/utils/audit-row-guard.test.ts > audit rows (AUDIT#*) across every stack > the pin form lookup policy may put no audit row but AUDIT#WS#* in voc-workspaces, and changes none (3h-S7) 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 110 skipped (111)
```

```
 ✓ lib/utils/audit-row-guard.test.ts > audit rows (AUDIT#*) across every stack > the pin form lookup policy may put no audit row but AUDIT#WS#* in voc-workspaces, and changes none (3h-S7) 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 110 skipped (111)
```

```
 ✓ lib/utils/audit-row-guard.test.ts > audit rows (AUDIT#*) across every stack > the pin form lookup policy may put no audit row but AUDIT#WS#* in voc-workspaces, and changes none (3h-S7) 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 110 skipped (111)
```

## Reasons

Over the synthesized app, the test asserts that the guard puts on the lookup policy the Denies of an `AUDIT#WS#*` writer: no audit row in any other partition and no change to one. Then a put Deny on it does not cancel the resolution policy's own audit put on the same role. Red on this break: the guard no longer recognises the policy as that writer, so it carries the wrong Denies. (Plumbing: nothing runs with RESOLVE off.)
- **Re-recorded** by voc-eval3/1: Re-recorded at train 11's frozen 1454d1a9e (its carries edited this test's file and moved its digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c), for its own evaluator (voc-eval3), at the Mac's 20:57 split of its moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change moved the digest; the test and its Break unchanged; taken for voc-eval (voc-lead's 19:0x: train 37's moved entries are voc-eval3's). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47's carry (688a5a0a4, voc-lead's carry log): not carried by m3-2-freeze; replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
