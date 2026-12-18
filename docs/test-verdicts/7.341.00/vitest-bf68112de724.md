---
item: 7.341.00
test: voc-datalake/lib/stacks/design-capture.test.ts::voc-design-capture in VocIngestionStack > reads a workspace's META status only on voc-workspaces, and is told the table (7.341.00)
digest: 03b537f45c5631b9ed735c5e2233be1f059e782c020fcdc8cec8e93000f0ab27
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-i/author
sha: ab80989d4d0395ad4675c7ef541dc4a7164ec3b7
tree: 739adfa8932896736a58025e101c269a2d8b668b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Company context per workspace, follow-ups 2, behind the projects' switch: the settings worker reads a workspace's design-tool tokens, strictly, only for a reference kind that uses them (Figma, GitHub), so an upload's refresh never fails on an unreadable token store; and no design worker (the settings worker's refresh, voc-design-capture's capture and its logo render) writes anything in a workspace that is not active: each checks the workspace's META status first, skips without a status check (fail closed), and fails on a status read that fails.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/design-capture.test.ts -t '^voc-design-capture in VocIngestionStack > reads a workspace'"'"'s META status only on voc-workspaces, and is told the table \(7\.341\.00\)$'
```

Every run below is this command with `--reporter=verbose` appended: vitest's default reporter prints no line for a
fast passing test when its output is not a terminal, and the verbose one prints each test's line; it changes nothing
of what runs. The red run is the test files' whole run on the break (the same suite, no `-t`).

## Break

The capture role loses its workspace status read: `grantWorkspaceStatusRead(role, props.workspacesTable)` in `lib/stacks/design-capture.ts` runs only when the table is undefined (never), which keeps the table in use so the app still compiles. In my scratch tree at train 4's frozen sha (4346cfeed, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lib/stacks/design-capture.ts b/voc-datalake/lib/stacks/design-capture.ts
--- a/voc-datalake/lib/stacks/design-capture.ts
+++ b/voc-datalake/lib/stacks/design-capture.ts
@@ -124,7 +124,7 @@
   kmsKey.grantEncryptDecrypt(role);
   // A workspace's capture or render writes only while the workspace is active, as every writer of a workspace's
   // data: its `META` status alone (lambda/shared/ws_repo.py workspace_is_active), never a name, slug or member.
-  grantWorkspaceStatusRead(role, props.workspacesTable);
+  if (props.workspacesTable === undefined) grantWorkspaceStatusRead(role, props.workspacesTable);
   acknowledgeNag(role, [BROWSER_STREAM_SUPPRESSION]);
   return role;
 }
```

## Red

```
 ❯ lib/stacks/design-capture.test.ts (12 tests | 1 failed | 11 skipped) 448ms
   ❯ voc-design-capture in VocIngestionStack (11)
     × reads a workspace's META status only on voc-workspaces, and is told the table (7.341.00) 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 11 skipped (12)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/design-capture.test.ts > voc-design-capture in VocIngestionStack > reads a workspace's META status only on voc-workspaces, and is told the table (7.341.00)
AssertionError: expected [] to strictly equal [ [ 'dynamodb:GetItem' ] ]
- Expected
+ Received
- [
-   [
-     "dynamodb:GetItem",
-   ],
- ]
+ []
 ❯ lib/stacks/design-capture.test.ts:90:42
     92|     expect(serviceEnvironmentOf(template).WORKSPACES_TABLE).toBeDefine…
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/design-capture.test.ts > voc-design-capture in VocIngestionStack > reads a workspace's META status only on voc-workspaces, and is told the table (7.341.00) 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ lib/stacks/design-capture.test.ts > voc-design-capture in VocIngestionStack > reads a workspace's META status only on voc-workspaces, and is told the table (7.341.00) 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ lib/stacks/design-capture.test.ts > voc-design-capture in VocIngestionStack > reads a workspace's META status only on voc-workspaces, and is told the table (7.341.00) 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

## Reasons

The synthesized ingestion stack's capture role holds the status read the workers' check needs, scoped to voc-workspaces' META status (`WS#*`; pk, sk, status), and the function is told the table (`WORKSPACES_TABLE`). Without the grant the check could not read the status; a wider grant would read more than the status. Red when the grant is dropped.
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c), for its own evaluator (voc-eval3), at the Mac's 20:57 split of its moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 739adfa8 at ab80989d4d0395ad4675c7ef541dc4a7164ec3b7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/245's; judged again on voc-eval's 23:01 split of 7.613.00's records at ab80989d4 (the CDK synth support moved).
