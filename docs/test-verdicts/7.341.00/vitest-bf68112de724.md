---
item: 7.341.00
test: voc-datalake/lib/stacks/design-capture.test.ts::voc-design-capture in VocIngestionStack > reads a workspace's META status only on voc-workspaces, and is told the table (7.341.00)
digest: f956ca6175d4360c9c624932e3cef1077a34afdd0857c1606036c4c874c44499
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-i/author
sha: 4346cfeeda48c35478e65ac259bfc09d0c5d05ab
tree: 4034be6836e93bdde0a79e1838789f149f58a2bf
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
index 1928310a5..d756667ff 100644
--- a/voc-datalake/lib/stacks/design-capture.ts
+++ b/voc-datalake/lib/stacks/design-capture.ts
@@ -124,7 +124,7 @@ function designCaptureRole(stack: cdk.Stack, props: DesignCaptureProps): iam.Rol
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

The test file run on this break (1 of 12 red, this one); its failure, at its own expectation:

```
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
     88|   it('reads a workspace\'s META status only on voc-workspaces, and is …
     89|     const status = statements().filter(isStatusRead);
     90|     expect(status.map((s) => s.actions)).toStrictEqual([['dynamodb:Get…
       |                                          ^
     91|     expect(JSON.stringify(status[0]?.condition)).toContain('"dynamodb:…
     92|     expect(serviceEnvironmentOf(template).WORKSPACES_TABLE).toBeDefine…


 Test Files  1 failed (1)
      Tests  1 failed | 11 passed (12)
```

## Green

Three runs of the command above after restoring the file (byte-equal), one at a time (Node 22.23.4 on this machine's
PATH; the engines pin asks for 24, which only the session's shim provides).

```
 ✓ lib/stacks/design-capture.test.ts > voc-design-capture in VocIngestionStack > reads a workspace's META status only on voc-workspaces, and is told the table (7.341.00) 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ lib/stacks/design-capture.test.ts > voc-design-capture in VocIngestionStack > reads a workspace's META status only on voc-workspaces, and is told the table (7.341.00) 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ lib/stacks/design-capture.test.ts > voc-design-capture in VocIngestionStack > reads a workspace's META status only on voc-workspaces, and is told the table (7.341.00) 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

## Reasons

The synthesized ingestion stack's capture role holds the status read the workers' check needs, scoped to voc-workspaces' META status (`WS#*`; pk, sk, status), and the function is told the table (`WORKSPACES_TABLE`). Without the grant the check could not read the status; a wider grant would read more than the status. Red when the grant is dropped.
