---
item: 7.615.00
test: voc-datalake/frontend/e2e/tests/workspace-source-erasure.spec.ts::a workspace's own whole-source erasure > in juniper, where the caller is only an editor, it offers no erasure of juniper's
digest: 2a00d732574c358e5e5e811dea3db9b7a8c75b5739488c6e03af7cbd034d96b0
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
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/workspace-source-erasure.spec.ts -g '(^| )a workspace'"'"'s own whole-source erasure in juniper, where the caller is only an editor, it offers no erasure of juniper'"'"'s$'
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
[1/1] [admin] › tests/workspace-source-erasure.spec.ts:88:3 › a workspace's own whole-source erasure › in juniper, where the caller is only an editor, it offers no erasure of juniper's
  1) [admin] › tests/workspace-source-erasure.spec.ts:88:3 › a workspace's own whole-source erasure › in juniper, where the caller is only an editor, it offers no erasure of juniper's 
    Error: workspace-source-erasure-02-editor: <e2e-out>/screens/admin-dark-workspace-source-erasure-02-editor.png
    expect(received).toEqual(expected) // deep equality
    - Expected  - 1
    + Received  + 3
    - Array []
    + Array [
    +   "Error: expect(locator).toHaveCount(expected) failed",
    + ]
  1 failed
    [admin] › tests/workspace-source-erasure.spec.ts:88:3 › a workspace's own whole-source erasure › in juniper, where the caller is only an editor, it offers no erasure of juniper's 
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone (each on a fresh mock):

```
[1/1] [admin] › tests/workspace-source-erasure.spec.ts:88:3 › a workspace's own whole-source erasure › in juniper, where the caller is only an editor, it offers no erasure of juniper's
  1 passed (5.3s)
```

```
[1/1] [admin] › tests/workspace-source-erasure.spec.ts:88:3 › a workspace's own whole-source erasure › in juniper, where the caller is only an editor, it offers no erasure of juniper's
  1 passed (5.2s)
```

```
[1/1] [admin] › tests/workspace-source-erasure.spec.ts:88:3 › a workspace's own whole-source erasure › in juniper, where the caller is only an editor, it offers no erasure of juniper's
  1 passed (5.0s)
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (a workspace's own whole source is offered to any member, not only its admins (d7510bee3's x1)).
- **real_path**: it drives the product's own code (erasureScope.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its expectation that juniper's editor is offered none fails.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a playwright test the gate's own command runs, named by itself.
