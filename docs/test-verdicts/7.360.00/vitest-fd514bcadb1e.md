---
item: 7.360.00
test: voc-datalake/lib/customer-data-deletes.test.ts::customer-data, workspace and audit deletes across every stack > voc-workspaces: only the workspaces and users APIs, the domain APIs' resolution and voc-retention write, each in its partitions
digest: f4d959b4ef9534cc29e09fd86a5bebc70755014b10cd41dc9066fb37bacf017a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 243444ff4c3751aeb0bdd501a5eb4e780fb693d0
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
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
--- a/voc-datalake/lib/utils/workspace-resolution-grants.ts
+++ b/voc-datalake/lib/utils/workspace-resolution-grants.ts
@@ -32,7 +32,7 @@
 export const WORKSPACE_RESOLUTION_POLICY_ID = 'WorkspaceResolutionPolicy';
 /** A workspace prototype's pin form lookup row in voc-workspaces (lambda/shared/workspace_routing.py `hold_lookup`,
  *  3h-S7): `FORM#pf_<16 hex>` / `META`, so never a feedback form's `FORM#ff_…` row. */
-const PIN_FORM_LOOKUP_PARTITION = 'FORM#pf_????????????????';
+const PIN_FORM_LOOKUP_PARTITION = 'FORM#*';
 /** The attributes its put writes (lambda/shared/workspace_routing.py `claim_lookup`: the key, `workspace_id` and
  *  `created_at`), so a put IAM allows over an existing row can carry nothing but routing fields. */
 const PIN_FORM_LOOKUP_ATTRIBUTES = ['pk', 'sk', 'workspace_id', 'created_at'] as const;
```

## Red

```
 ❯ lib/customer-data-deletes.test.ts (47 tests | 1 failed | 46 skipped) 50ms
   ❯ customer-data, workspace and audit deletes across every stack (35)
     × voc-workspaces: only the workspaces and users APIs, the domain APIs' resolution and voc-retention write, each in its partitions 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 46 skipped (47)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/customer-data-deletes.test.ts > customer-data, workspace and audit deletes across every stack > voc-workspaces: only the workspaces and users APIs, the domain APIs' resolution and voc-retention write, each in its partitions
AssertionError: expected { …(10) } to strictly equal { …(10) }
- Expected
+ Received
-     "FORM#pf_????????????????",
+     "FORM#*",
 ❯ lib/customer-data-deletes.test.ts:506:21
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/customer-data-deletes.test.ts > customer-data, workspace and audit deletes across every stack > voc-workspaces: only the workspaces and users APIs, the domain APIs' resolution and voc-retention write, each in its partitions 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 46 skipped (47)
```

```
 ✓ lib/customer-data-deletes.test.ts > customer-data, workspace and audit deletes across every stack > voc-workspaces: only the workspaces and users APIs, the domain APIs' resolution and voc-retention write, each in its partitions 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 46 skipped (47)
```

```
 ✓ lib/customer-data-deletes.test.ts > customer-data, workspace and audit deletes across every stack > voc-workspaces: only the workspaces and users APIs, the domain APIs' resolution and voc-retention write, each in its partitions 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 46 skipped (47)
```

## Reasons

Over every synthesized stack, the test lists each role and policy that writes voc-workspaces with the partitions it may write (`WORKSPACE_WRITERS`), and asserts the synthesized grants are exactly those. Since this release the lookup policy's entry is `FORM#pf_` plus 16 `?`. Red on this break: the policy writes `FORM#*`, every form's lookup row, a feedback form's included, which the list does not allow. (Plumbing: nothing runs with RESOLVE off.)
- **Re-recorded** by voc-eval3/1: Re-recorded at train 11's frozen 1454d1a9e (its carries moved this test's digest and the code the recorded break changed): the break remade on today's code (the same change to the same line), red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 13's frozen 93eddc019 (its carries edited this test's file and moved its digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c), for its own evaluator (voc-eval3), at the Mac's 20:57 split: a later carry (voc-mp-g's S7 stack) moved this test's digest and rewrote the lines its earlier Break named (the pin form lookup grant now in lib/utils/workspace-resolution-grants.ts; the logo keys written out per scope). The Break above is the earlier verdict's own wall, refitted to the lines as they are now; the Red and Green are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 23 (at 05fd5383d): a later carry edited this test's file or its chain, which moved its digest, and the verdict carry (7.423.00) moved it for an evaluator. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 27 (at a38210c7d): a later carry edited this test's file or its chain, which moved its digest. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 28 (at f8fa1920e, run on its staged tree b769940a), for its own evaluator where that is another (voc-lead's split of train 28's moved entries): a later carry edited this test's file or its chain, which moved its digest. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 30 (at 5a86bab0d, run on its staged tree ad970e4a), for its own evaluator where that is another (voc-lead's split of train 30's moved entries): a later carry edited this test's file or its chain, which moved its digest. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 31 (at 698db5706, staged tree 25b4f4f77) as 7.360.00, taken for voc-eval (its 00:05 split by file): a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 33's frozen sha (418943abe) with voc-lead's landing fix staged (tree 1dfa6384), taken for voc-eval2 (voc-lead's 09:2x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 36's frozen sha (ec9a1890a, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change and the landing fix (shared/workspace_deletes.py) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 41 (at e95dcaafd): a later carry (7.539.00) edited this test's file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.360.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree bdd6e0f8 at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
