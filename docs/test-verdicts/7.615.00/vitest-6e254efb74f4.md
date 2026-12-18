---
item: 7.615.00
test: voc-datalake/frontend/src/components/SourcesManager/erasurePanels.moved.test.tsx::SourceErasurePanel in a workspace other than default (7.615.00) > tells an editor of acme, by the caller's own list, that only its admins can, and reads and sends nothing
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/erasurePanels.moved.test.tsx -t '^SourceErasurePanel in a workspace other than default \(7\.615\.00\) > tells an editor of acme, by the caller'"'"'s own list, that only its admins can, and reads and sends nothing$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

d7510bee3's pre-judge break x1 on erasureScope.ts. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/components/SourcesManager/erasureScope.ts
+++ b/voc-datalake/frontend/src/components/SourcesManager/erasureScope.ts
@@ -96,1 +96,1 @@
-    ...(access.role === 'admin' ? [{ workspaceId }] : []),
+    ...[{ workspaceId }],
```

## Red

```
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx (42 tests | 1 failed | 41 skipped) 5092ms
   ❯ SourceErasurePanel in a workspace other than default (7.615.00) (6)
     × tells an editor of acme, by the caller's own list, that only its admins can, and reads and sends nothing 5090ms
 Test Files  1 failed (1)
      Tests  1 failed | 41 skipped (42)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel in a workspace other than default (7.615.00) > tells an editor of acme, by the caller's own list, that only its admins can, and reads and sends nothing
TestingLibraryElementError: Unable to find an element with the text: Only the administrators of Acme Outfitters can delete a whole source's data here. Ask one of them.. This could be because the text is broken up by multiple elements. In this case, you can provide a function for your text matcher to make your matcher more flexible.
 ❯ waitForWrapper node_modules/@testing-library/dom/dist/wait-for.js:163:27
 ❯ node_modules/@testing-library/dom/dist/query-helpers.js:86:33
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx:366:35
    367|         + "source's data here. Ask one of them.")).toHaveAttribute('ro…
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel in a workspace other than default (7.615.00) > tells an editor of acme, by the caller's own list, that only its admins can, and reads and sends nothing 99ms
 Test Files  1 passed (1)
      Tests  1 passed | 41 skipped (42)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel in a workspace other than default (7.615.00) > tells an editor of acme, by the caller's own list, that only its admins can, and reads and sends nothing 102ms
 Test Files  1 passed (1)
      Tests  1 passed | 41 skipped (42)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel in a workspace other than default (7.615.00) > tells an editor of acme, by the caller's own list, that only its admins can, and reads and sends nothing 101ms
 Test Files  1 passed (1)
      Tests  1 passed | 41 skipped (42)
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (d7510bee3's pre-judge break x1 on erasureScope.ts).
- **real_path**: it drives the product's own code (erasureScope.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
