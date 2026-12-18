---
item: 7.610.00
test: voc-datalake/frontend/src/components/SourcesManager/erasurePanels.moved.test.tsx::SourceErasurePanel once moved > shows Try again's read running as the access check, its button gone until it answers, one read (7.611.00)
digest: 6ddccb5a34bc3bb8724a3d1df49ccd0de495d2c41e0bdec1cc65c5b727b1c9ce
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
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

M3 on b- and the owner's follow-ups: M3's applied run no longer refuses under its own freeze, and a failed retention run names its error; M1 refuses while voc-projects' TTL is off, without ever closi…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/erasurePanels.moved.test.tsx -t '^SourceErasurePanel once moved > shows Try again'"'"'s read running as the access check, its button gone until it answers, one read \(7\.611\.00\)$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's ff213300b38bc3b1aa43c2a1db4ecb18276d28fb (tree 443bc53b: 2bd043e0e with voc-mp-g's 7.611.00 follow-ups, which add this test), the gate's own pinned command. The author's tree was not edited.

## Break

The Try again button kept, pressable, beside the access check's status while the read again runs. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/components/SourcesManager/SourceErasurePanel.tsx
+++ b/voc-datalake/frontend/src/components/SourcesManager/SourceErasurePanel.tsx
@@ -111,1 +111,1 @@
-      <AccessNote failed={failed} retry={retry} failedText={t('defaultAccessFailed')}
+      <AccessNote failed={failed || pending} retry={retry} failedText={t('defaultAccessFailed')}  // voc-eval2 refit
```

## Red

```
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx (42 tests | 1 failed | 41 skipped) 5113ms
   ❯ SourceErasurePanel once moved (6)
     × shows Try again's read running as the access check, its button gone until it answers, one read (7.611.00) 5111ms
 Test Files  1 failed (1)
      Tests  1 failed | 41 skipped (42)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > shows Try again's read running as the access check, its button gone until it answers, one read (7.611.00)
TestingLibraryElementError: Unable to find an element with the text: Checking your access to the default workspace…. This could be because the text is broken up by multiple elements. In this case, you can provide a function for your text matcher to make your matcher more flexible.
 ❯ waitForWrapper node_modules/@testing-library/dom/dist/wait-for.js:163:27
 ❯ node_modules/@testing-library/dom/dist/query-helpers.js:86:33
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx:302:37
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > shows Try again's read running as the access check, its button gone until it answers, one read (7.611.00) 126ms
 Test Files  1 passed (1)
      Tests  1 passed | 41 skipped (42)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > shows Try again's read running as the access check, its button gone until it answers, one read (7.611.00) 128ms
 Test Files  1 passed (1)
      Tests  1 passed | 41 skipped (42)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > shows Try again's read running as the access check, its button gone until it answers, one read (7.611.00) 125ms
 Test Files  1 passed (1)
      Tests  1 passed | 41 skipped (42)
```

## Reasons

- **tests_item**: the test pins 7.610.00's Try again on the whole-source panel (voc-lead's 05:03 ruling: that release
  shipped it): while the read again runs, the access check's status is shown, no alert and no button to press again,
  and exactly one read of the caller's workspaces is made; then the form. The break above breaks the second of these.
- **real_path**: it drives the product's own panel (SourceErasurePanel.tsx) and hook (erasureScope.ts, React Query)
  with only the API transport (`fetchApi`) faked by the test; what it asserts is what the panel renders and reads.
  A break calling `retry` twice per click stays green: React Query merges the two refetches into one read, so the
  count pins the reads the server sees, not the handler's calls.
- **fails_on_break**: with the break above it fails at its own assertion: its `toStrictEqual` of the status's role, the alert, the Try again button and the reads made receives the button where `null` is expected. A second break, `retry` reading nothing (erasureScope.ts), turns it red at its own `findByText` of the status, and `pending: false` does the same.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
- **Refitted** by voc-eval2/1 at 2038bc33e: the Break above is the earlier one's rule on the code as 7.615.00 left it (Try again's button kept while its read runs: `AccessNote` holds the note and the button now, so the read running is drawn as the failure with its button); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
