---
item: 7.615.00
test: voc-datalake/frontend/src/components/SourcesManager/erasurePanels.moved.test.tsx::erasureScope > offers a workspace's admins its whole source, and a deployment admin the deployment's before the move
digest: 6ddccb5a34bc3bb8724a3d1df49ccd0de495d2c41e0bdec1cc65c5b727b1c9ce
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The Kiro CLI harness, end to end: a deployment's Kiro key stored from the app (an SSM SecureString the API writes and never reads back), read only by a Kiro session under a policy of its own launch;…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/erasurePanels.moved.test.tsx -t '^erasureScope > offers a workspace'"'"'s admins its whole source, and a deployment admin the deployment'"'"'s before the move$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

A workspace's own whole source is offered to any member, not only its admins (d7510bee3's x1). In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/components/SourcesManager/erasureScope.ts
+++ b/voc-datalake/frontend/src/components/SourcesManager/erasureScope.ts
@@ -96,1 +96,1 @@
-    ...(access.role === 'admin' ? [{ workspaceId }] : []),
+    ...[{ workspaceId }],
```

## Red

```
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx (42 tests | 1 failed | 41 skipped) 9ms
   ❯ erasureScope (14)
     × offers a workspace's admins its whole source, and a deployment admin the deployment's before the move 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 41 skipped (42)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/components/SourcesManager/erasurePanels.moved.test.tsx > erasureScope > offers a workspace's admins its whole source, and a deployment admin the deployment's before the move
AssertionError: expected [ { …(3) }, { …(3) }, { …(3) }, …(3) ] to strictly equal [ { …(3) }, { …(3) }, { …(3) }, …(3) ]
- Expected
+ Received
+       {
+         "workspaceId": "ws_01JCACME0000000000000000A1",
+       },
-     "scope": "deployment",
+     "scope": {
+       "workspaceId": "ws_01JCACME0000000000000000A1",
+   },
-     "choices": [],
+     "choices": [
+       {
+         "workspaceId": "ws_01JCACME0000000000000000A1",
+       },
+     ],
-     "scope": null,
+     "scope": {
+       "workspaceId": "ws_01JCACME0000000000000000A1",
+     },
+   {
+     "choices": [
-     "choices": [],
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > erasureScope > offers a workspace's admins its whole source, and a deployment admin the deployment's before the move 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 41 skipped (42)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > erasureScope > offers a workspace's admins its whole source, and a deployment admin the deployment's before the move 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 41 skipped (42)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > erasureScope > offers a workspace's admins its whole source, and a deployment admin the deployment's before the move 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 41 skipped (42)
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (a workspace's own whole source is offered to any member, not only its admins (d7510bee3's x1)).
- **real_path**: it drives the product's own code (erasureScope.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation of the admins-only choice fails.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
